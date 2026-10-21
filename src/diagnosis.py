"""Bayesian physical diagnosis.

Hidden state: theta = (mass, friction) on a log-spaced posterior grid. Hypotheses are regions
of that grid:
    H1 mass increased only, H2 friction decreased only, H3 both, H4 nominal (the mismatch is noise),
with region thresholds from configs/experiments.yaml. The belief over hypotheses is the
posterior mass inside each region. Because it is a full distribution, mass-vs-friction
ambiguity is represented explicitly as posterior spread, never forced into a single label.

Observation model (calibrated by scripts/calibrate_obs_model.py on dedicated seeds):
for every segment (the passive attempt or a probe) and feature, the per-grid-point mean and
std of the feature, interpolated in log(m), log(mu). Continuous features use a Student-t
likelihood (nu = 4, robust to outlier seeds). Binary events (alarm, reflex) are Bernoulli.
"""
from __future__ import annotations

import math
import os

import numpy as np
import pandas as pd
from scipy.interpolate import RegularGridInterpolator
from scipy.special import gammaln

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HYPS = ("H1", "H2", "H3", "H4")
NU = 4.0

# feature sets per segment; "track" replaces "force" in the no-force-signal ablation
SEGMENT_FEATURES = {
    "passive": {"binary": ["alarm"], "cont": ["d_obj", "force", "alarm_delay"]},
    "probe": {"binary": ["reflex"], "cont": ["d_obj", "force"]},
    "probe_ramp": {"binary": ["reflex"], "cont": ["d_obj", "force", "f_slip"]},
}


def _seg_kind(seg: str) -> str:
    return "passive" if seg == "passive" else ("probe_ramp" if seg.startswith("slip_ramp") else "probe")


def _t_logpdf(x, mu, sd):
    z = (x - mu) / sd
    return (gammaln((NU + 1) / 2) - gammaln(NU / 2) - 0.5 * np.log(NU * np.pi) - np.log(sd)
            - (NU + 1) / 2 * np.log1p(z * z / NU))


class ObservationModel:
    def __init__(self, exp: dict, raw_csv: str | list | None = None, use_force: bool = True):
        om = exp["obs_model"]
        self.exp, self.use_force = exp, use_force
        paths = raw_csv if isinstance(raw_csv, list) else [raw_csv or os.path.join(ROOT, "results/obs_model/raw.csv")]
        df = pd.concat([pd.read_csv(p if os.path.isabs(p) else os.path.join(ROOT, p)) for p in paths], ignore_index=True)
        n = om["n_calib"]
        self.cm = np.geomspace(*om["calib_mass"], n)
        self.cf = np.geomspace(*om["calib_friction"], n)
        self.pm = np.geomspace(*om["calib_mass"], om["post_n"])
        self.pf = np.geomspace(*om["calib_friction"], om["post_n"])
        PM, PF = np.meshgrid(self.pm, self.pf, indexing="ij")
        self.PM, self.PF = PM, PF
        pts = np.stack([np.log(PM).ravel(), np.log(PF).ravel()], 1)
        self.floor = om["std_floor"]
        self.pfloor = om["prob_floor"]
        self.tables = {}
        for seg, g in df.groupby("segment"):
            kind = SEGMENT_FEATURES[_seg_kind(seg)]
            cont = [("track" if (c == "force" and not use_force) else c) for c in kind["cont"]]
            tab = {"cont": cont, "binary": kind["binary"], "mean": {}, "sd": {}, "p": {}}
            for b in kind["binary"]:
                P = np.zeros((n, n))
                for (i, j), x in g.groupby(["i", "j"]):
                    v = x[b].astype(float).values
                    P[i, j] = (v.sum() + 0.5) / (len(v) + 1.0)          # Jeffreys-smoothed
                tab["p"][b] = np.clip(self._interp(P, pts), self.pfloor, 1 - self.pfloor).reshape(PM.shape)
            for c in cont:
                M, S, ok = np.full((n, n), np.nan), np.full((n, n), np.nan), np.zeros((n, n), bool)
                cond = g[~g.reflex.astype(bool)] if "reflex" in kind["binary"] else g[g.alarm.astype(bool)]
                for (i, j), x in cond.groupby(["i", "j"]):
                    v = x[c].dropna().values
                    if len(v):
                        M[i, j], ok[i, j] = v.mean(), True
                        S[i, j] = math.sqrt(v.var() + self.floor[c] ** 2)
                M, S = self._fill(M, ok), self._fill(S, ok)
                tab["mean"][c] = self._interp(M, pts).reshape(PM.shape)
                tab["sd"][c] = np.exp(self._interp(np.log(S), pts)).reshape(PM.shape)
            self.tables[seg] = tab
        self.segments = list(self.tables)

    def _interp(self, A, pts):
        f = RegularGridInterpolator((np.log(self.cm), np.log(self.cf)), A, bounds_error=False, fill_value=None)
        return f(pts)

    @staticmethod
    def _fill(A, ok):
        """Nearest-neighbour fill of grid points without samples."""
        if ok.all():
            return A
        idx = np.argwhere(ok)
        B = A.copy()
        for i, j in np.argwhere(~ok):
            k = np.argmin(((idx - [i, j]) ** 2).sum(1))
            B[i, j] = A[tuple(idx[k])]
        return B

    def loglik(self, seg: str, y: dict, temperature: float = 1.0) -> np.ndarray:
        """Log-likelihood of one observed feature vector over the posterior grid."""
        tab = self.tables[seg]
        ll = np.zeros_like(self.PM)
        for b in tab["binary"]:
            if b in y and y[b] is not None:
                ll += np.log(tab["p"][b]) if bool(y[b]) else np.log1p(-tab["p"][b])
        gate = bool(y.get("alarm", True)) if seg == "passive" else not bool(y.get("reflex", False))
        if gate:
            for c in tab["cont"]:
                v = y.get(c, np.nan)
                if v is not None and np.isfinite(v):
                    ll += _t_logpdf(v, tab["mean"][c], tab["sd"][c])
        return ll / temperature

    def sample(self, seg: str, flat_idx: np.ndarray, rng: np.random.Generator) -> list[dict]:
        """Draw predicted observations for grid points (flat indices) from the model."""
        tab = self.tables[seg]
        out = [dict() for _ in flat_idx]
        for b in tab["binary"]:
            p = tab["p"][b].ravel()[flat_idx]
            ev = rng.random(len(flat_idx)) < p
            for o, e in zip(out, ev):
                o[b] = bool(e)
        for c in tab["cont"]:
            mu, sd = tab["mean"][c].ravel()[flat_idx], tab["sd"][c].ravel()[flat_idx]
            v = mu + sd * rng.standard_t(NU, len(flat_idx))
            for o, x in zip(out, v):
                o[c] = float(x)
        return out


class Belief:
    """Grid posterior over (mass, friction) with a hypothesis-level summary and full history."""

    def __init__(self, model: ObservationModel, exp: dict, temperature: float = 1.0, box_weight: float | None = None):
        self.m, self.exp, self.T = model, exp, temperature
        self.box_weight = exp["prior"]["box_weight"] if box_weight is None else box_weight
        r = exp["hypothesis_regions"]
        heavy, slip = model.PM > r["mass_threshold"], model.PF < r["friction_threshold"]
        self.masks = {"H1": heavy & ~slip, "H2": ~heavy & slip, "H3": heavy & slip, "H4": ~heavy & ~slip}
        self.logp = self._prior(exp)
        self.history: list[dict] = []
        self._record("prior", None)

    def _prior(self, exp) -> np.ndarray:
        """Equal weight on the four dev boxes (uniform within each, in log space), plus a
        broad uniform component so values outside the boxes remain possible."""
        w = self.box_weight
        boxes = exp["conditions"]["dev"]
        P = np.zeros_like(self.m.PM)
        for rg in boxes.values():
            inbox = ((self.m.PM >= rg["mass"][0]) & (self.m.PM <= rg["mass"][1]) &
                     (self.m.PF >= rg["friction"][0]) & (self.m.PF <= rg["friction"][1]))
            if inbox.any():
                P += w / len(boxes) * inbox / inbox.sum()
        P += (1 - w) / P.size
        return np.log(P)

    @property
    def post(self) -> np.ndarray:
        p = np.exp(self.logp - self.logp.max())
        return p / p.sum()

    def hyp_probs(self, post=None) -> dict:
        p = self.post if post is None else post
        return {h: float(p[mk].sum()) for h, mk in self.masks.items()}

    @staticmethod
    def entropy(hp: dict) -> float:
        v = np.array([x for x in hp.values() if x > 0])
        return float(-(v * np.log(v)).sum())

    def update(self, seg: str, y: dict):
        self.logp = self.logp + self.m.loglik(seg, y, self.T)
        self._record(seg, y)

    def estimates(self, post=None) -> dict:
        p = self.post if post is None else post
        lm, lf = np.log(self.m.PM), np.log(self.m.PF)
        return {"mass_mean": float(np.exp((p * lm).sum())), "fric_mean": float(np.exp((p * lf).sum())),
                "mass_sd_log": float(np.sqrt((p * (lm - (p * lm).sum()) ** 2).sum())),
                "fric_sd_log": float(np.sqrt((p * (lf - (p * lf).sum()) ** 2).sum()))}

    def _record(self, seg, y):
        hp = self.hyp_probs()
        self.history.append({"segment": seg, **{f"p_{h}": v for h, v in hp.items()},
                             "entropy": self.entropy(hp), **self.estimates(),
                             "obs": None if y is None else {k: (None if (isinstance(v, float) and not np.isfinite(v)) else v)
                                                            for k, v in y.items()}})

    def map_hypothesis(self) -> tuple[str, float]:
        hp = self.hyp_probs()
        h = max(hp, key=hp.get)
        return h, hp[h]
