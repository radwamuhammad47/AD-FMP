"""External correction layer for the frozen policy (the policy itself is never modified).

A correction is c = (grip_force F, configured payload L). ``CorrectedPolicy`` intercepts the
frozen policy's actions and replaces only these two fields, logging the original action, the
applied correction, the executed action and the reason. Payload protocol: at lift start the
configured load is min(L, L_pre) (an object still resting on the table must not look like a
collision); once the object is observed to have risen 3 mm it ramps to L over 0.3 s.

Cause-specific rules (``hypothesis_corrections``) build one correction per hypothesis from the
posterior conditioned on that hypothesis's region. ``choose_correction`` selects the one with
the highest expected success under the full posterior, using a calibrated success model.
If no correction is expected to succeed (E[S] below ``abort_below``), it stops safely.
"""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass

import numpy as np
from scipy.special import expit

from .base_policy import FROZEN_PARAMS, FrozenLiftPolicy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = 9.81
F_SAFE_MAX = 35.0       # N: correction grip ceiling (object damage limit is 40 N)
F_MIN = FROZEN_PARAMS["grasp_force"]
L_MAX = 1.8             # kg: payload ceiling for corrections
L_PRE = 1.0             # kg: max configured payload before lift-off is observed


@dataclass(frozen=True)
class Correction:
    grip_force: float
    load: float
    label: str = ""
    reason: str = ""

    @staticmethod
    def nominal() -> "Correction":
        return Correction(FROZEN_PARAMS["grasp_force"], FROZEN_PARAMS["load_mass"], "none", "no correction")


class CorrectedPolicy:
    """Wraps the frozen policy; only grip force and payload configuration are overridden."""

    def __init__(self, ctrl_dt: float, corr: Correction):
        self.policy = FrozenLiftPolicy(ctrl_dt)
        self.corr = corr
        self.dt = ctrl_dt
        self.log: list[dict] = []
        self.lift_ref = None
        self.ramp_t = None

    def reset(self, obs, block_half_height):
        self.policy.reset(obs, block_half_height)
        self.lift_ref, self.ramp_t = None, None

    @property
    def phase(self):
        return self.policy.phase

    @property
    def done(self):
        return self.policy.done

    def act(self, obs):
        orig = self.policy.act(obs)
        a = orig.copy()
        c = self.corr
        if a.grip_mode == "grasp":
            a.grip_force = float(np.clip(c.grip_force, 0.0, F_SAFE_MAX))
        if orig.load_mass is not None:
            if self.lift_ref is None:
                self.lift_ref = float(obs["obj_pos"][2])
            lifted = obs["obj_pos"][2] - self.lift_ref > 0.003
            if lifted and self.ramp_t is None:
                self.ramp_t = 0.0
            L0 = min(c.load, L_PRE)
            if self.ramp_t is not None:
                self.ramp_t += self.dt
                s = min(1.0, self.ramp_t / 0.3)
                a.load_mass = float(L0 + s * (min(c.load, L_MAX) - L0))
            else:
                a.load_mass = float(L0)
        if not self.log or self.log[-1]["phase"] != a.phase:
            self.log.append({"phase": a.phase, "orig_grip": orig.grip_force, "orig_load": orig.load_mass,
                             "applied_grip": a.grip_force, "applied_load": a.load_mass,
                             "correction": c.label, "reason": c.reason})
        return a


class SuccessModel:
    """P(success | m, mu, F, L) for a corrected attempt, calibrated on simulation:
        P_hold   = sigmoid((log(2 mu F / (m g)) - b0) / s0)
        height error | held ~ N(a1 (m - L) + b1, s1^2)
        P_height = P(|err| <= tol)
        P_reflex: |m - L| g > reflex threshold (with a margin) => 0
        damage:   F > 40 N => 0
    """

    def __init__(self, params: dict | None = None, path: str | None = None):
        if params is None:
            with open(path or os.path.join(ROOT, "results/success_model/params.json")) as f:
                params = json.load(f)
        self.p = params

    def prob(self, m, mu, F, L):
        p = self.p
        m, mu = np.asarray(m, float), np.asarray(mu, float)
        hold = expit((np.log(2 * mu * F / (m * G)) - p["b0"]) / p["s0"])
        mean = p["a1"] * (m - L) + p["b1"]
        from scipy.stats import norm
        ph = norm.cdf((p["tol"] - mean) / p["s1"]) - norm.cdf((-p["tol"] - mean) / p["s1"])
        ok = (np.abs(m - L) * G < p["reflex_margin"]) & (F <= p.get("grip_limit", p["damage_force"]))
        return hold * ph * ok


def required_grip(m: float, mu: float, sm: SuccessModel, target_hold: float = 0.97) -> float:
    """Smallest grip force with predicted P_hold >= target (inverts the hold model)."""
    p = sm.p
    logit = np.log(target_hold / (1 - target_hold))
    return float(m * G / (2 * mu) * np.exp(p["b0"] + p["s0"] * logit))


F_GRID = np.round(np.linspace(F_MIN, F_SAFE_MAX, 28), 3)          # 1 N steps
L_GRID = np.round(np.arange(0.3, L_MAX + 1e-9, 0.05), 3)


def hypothesis_corrections(belief, sm: SuccessModel, f_max: float = F_SAFE_MAX, tie: float = 0.005,
                           post=None) -> dict[str, Correction]:
    """One cause-specific correction per hypothesis, optimised for expected success under the
    posterior conditioned on that hypothesis's region (not a point estimate):
      H4: no change (the mismatch was noise)
      H2: payload unchanged, grip F optimised
      H1/H3: payload L and grip F optimised
    Among near-ties (within ``tie`` of the best), the smallest grip force is chosen."""
    post = belief.post if post is None else post
    PM, PF = belief.m.PM.ravel(), belief.m.PF.ravel()
    Fg = F_GRID[F_GRID <= f_max + 1e-9]
    out = {}
    for h, mk in belief.masks.items():
        w = (post * mk).ravel()
        if w.sum() <= 1e-12:
            continue
        w = w / w.sum()
        est = belief.estimates((w / w.sum()).reshape(post.shape))
        if h == "H4":
            out[h] = Correction(F_MIN, FROZEN_PARAMS["load_mass"], "H4", "mismatch attributed to noise: resume unchanged")
            continue
        keep = w > 1e-6 * w.max()                       # prune negligible grid points for speed
        wk, mk_, fk = w[keep], PM[keep], PF[keep]
        Ls = np.array([FROZEN_PARAMS["load_mass"]]) if h == "H2" else L_GRID
        S = sm.prob(mk_[:, None, None], fk[:, None, None], Fg[None, :, None], Ls[None, None, :])
        ES = np.tensordot(wk, S, axes=(0, 0))           # (F, L)
        best = ES.max()
        fi, li = np.argwhere(ES >= best - tie)[0]       # smallest F among near-ties (F is axis 0)
        F, L = float(Fg[fi]), float(Ls[li])
        why = {"H1": f"mass increased (m~{est['mass_mean']:.2f} kg): payload {L:.2f} kg, grip {F:.0f} N",
               "H2": f"friction decreased (mu~{est['fric_mean']:.2f}): grip {F:.0f} N, payload unchanged",
               "H3": f"mass up, friction down (m~{est['mass_mean']:.2f}, mu~{est['fric_mean']:.2f}): payload {L:.2f}, grip {F:.0f} N"}[h]
        out[h] = Correction(F, L, h, why)
    return out


def expected_success(belief, sm: SuccessModel, c: Correction, post=None) -> float:
    p = belief.post if post is None else post
    return float((p * sm.prob(belief.m.PM, belief.m.PF, c.grip_force, c.load)).sum())


def choose_correction(belief, sm: SuccessModel, abort_below: float = 0.1, post=None,
                      f_max: float = F_SAFE_MAX) -> tuple[Correction | None, dict]:
    """Cause-specific candidate with the highest posterior expected success, or None (safe stop)."""
    cands = hypothesis_corrections(belief, sm, f_max=f_max, post=post)
    es = {h: expected_success(belief, sm, c, post) for h, c in cands.items()}
    best = max(es, key=es.get)
    info = {"expected_success": es, "candidates": {h: asdict(c) for h, c in cands.items()}, "chosen": best}
    if es[best] < abort_below:
        info["chosen"] = "abort"
        return None, info
    return cands[best], info
