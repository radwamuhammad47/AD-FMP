"""Method compositions (A-G). Every agent sees only env.observe() and its own commands."""
from __future__ import annotations

from .base_policy import FrozenLiftPolicy
from .outcome_monitor import OutcomeMonitor


class MonitoredFrozenAgent:
    """Frozen policy + outcome monitor, *no* intervention (used to evaluate the detector)."""
    name = "A_frozen_monitored"

    def __init__(self, env_info: dict, monitor_cal=None, features=None):
        self.info = env_info
        self.policy = FrozenLiftPolicy(env_info["ctrl_dt"])
        self.monitor = OutcomeMonitor(cal=monitor_cal, **({"features": features} if features else {}))
        self.attempt = 0
        self._prev_phase = None
        self.load_cfg = 0.0

    def reset(self, obs):
        self.policy.reset(obs, self.info["block_half_height"])
        self._prev_phase = None
        self.monitor.ref = None

    def act(self, obs):
        if self.policy.phase in ("lift", "hold") and self.monitor.ref is not None:
            self.monitor.update(obs)
        a = self.policy.act(obs)
        if a.load_mass is not None:
            self.load_cfg = a.load_mass
        if a.phase == "lift" and self._prev_phase != "lift":
            self.monitor.start(obs, self.load_cfg)
        self._prev_phase = a.phase
        return a

    @property
    def done(self):
        return self.policy.done

    def summary(self):
        return monitor_summary(self.monitor)


def monitor_summary(mon) -> dict:
    out = {"alarm": mon.alarm, "alarm_delay": (mon.alarm_t - mon.ref["t0"]) if mon.alarm else None,
           "alarm_feature": None}
    if mon.alarm:
        h = next(x for x in mon.history if x["t"] == mon.alarm_t)
        out["alarm_feature"] = max((k for k in h if k.startswith("z_")), key=lambda k: abs(h[k]))[2:]
    return out


# ---------------------------------------------------------------------------------------------
import numpy as np  # noqa: E402

from .action_corrector import (Correction, CorrectedPolicy, F_MIN, F_SAFE_MAX, L_MAX,  # noqa: E402
                               choose_correction, expected_success, required_grip)
from .diagnosis import Belief  # noqa: E402
from .probes import PROBE_LIBRARY, ProbeSegment, SafeStop, passive_features  # noqa: E402

RETRY_TIME = 7.0     # s reserved for the corrected attempt (frozen policy duration ~6.4 s + margin)
G = 9.81


class DiagnosticAgent:
    """Frozen attempt + monitor -> (alarm) safe stop -> deliberate -> [probes] -> corrected retry.

    mode:
      B_fixed      fixed correction, no diagnosis
      C_random     random safe probes + diagnosis + cause-specific correction
      D_passive    diagnosis from the failed attempt only
      E_active     active probe selection (EIG - costs) + cause-specific correction
      E_fixedprobe one fixed probe + diagnosis + cause-specific correction (M4 comparison)
      F_oracle     true (m, mu) given to the correction rule (upper bound, not deployable)
      G_sysid      classical payload ID: firm weigh probe, L = m_hat, grip = max safe
    """

    def __init__(self, env_info, mode, monitor_cal, model=None, sm=None, selector=None, params=None,
                 truth=None, seed=0):
        self.info, self.mode, self.p = env_info, mode, dict(params or {})
        self.name = mode
        self.model, self.sm, self.selector = model, sm, selector
        self.truth = truth
        self.rng = np.random.default_rng([seed, 4242])
        self.monitor = OutcomeMonitor(cal=monitor_cal, **({"features": self.p["monitor_features"]}
                                                           if "monitor_features" in self.p else {}))
        self.budget = env_info["cfg"]["task"]["time_budget"]
        self.attempt = 0
        self.events: list[dict] = []
        self.probes_run: list[str] = []
        self.belief = None
        self.correction = None
        self.decision_info = {}

    # ------------------------------------------------------------------ lifecycle
    def reset(self, obs):
        self.policy = FrozenLiftPolicy(self.info["ctrl_dt"])
        self.policy.reset(obs, self.info["block_half_height"])
        self.state, self._prev_phase, self.load_cfg = "attempt", None, 0.0
        self.seg = None
        self._done = False

    @property
    def done(self):
        return self._done

    def _grasp_pose(self):
        return {"x": self.policy.obj0[0], "y": self.policy.obj0[1], "z": self.policy.grasp_z, "yaw": self.policy.yaw}

    def act(self, obs):
        if self.state == "attempt":
            if self.policy.phase in ("lift", "hold") and self.monitor.ref is not None:
                self.monitor.update(obs)
            if self.monitor.alarm:
                self.events.append({"t": obs["t"], "event": "alarm", **monitor_summary(self.monitor)})
                self.seg = SafeStop(self.info["ctrl_dt"], self._grasp_pose(), obs, self.policy.p["grasp_force"])
                self.state = "safestop"
                return self.act(obs)
            a = self.policy.act(obs)
            if a.load_mass is not None:
                self.load_cfg = a.load_mass
            if a.phase == "lift" and self._prev_phase != "lift":
                self.monitor.start(obs, self.load_cfg)
            self._prev_phase = a.phase
            if self.policy.done:
                self._done = True
            return a
        if self.state in ("safestop", "probe"):
            a = self.seg.act(obs)
            if self.seg.done:
                if self.state == "probe":
                    y = self.seg.features()
                    self.events.append({"t": obs["t"], "event": "probe_done", "probe": self.seg.spec.name, "obs": y})
                    if self.belief is not None:
                        self.belief.update(self.seg.spec.name, y)
                    self._last_probe_obs = y
                self.gp = self.seg.gp
                self._deliberate(obs)
            return a
        if self.state == "retry":
            a = self.retry.act(obs)
            a.phase = a.phase              # retry phases keep the policy's names (used by evaluation)
            if self.retry.done:
                self._done = True
            return a
        # aborted: hold still with open fingers
        from .base_policy import Action
        self._done = True
        return Action(np.array(obs["ee_target"]), self.gp["yaw"], "move", grip_width=0.08, phase="aborted")

    # ------------------------------------------------------------------ deliberation
    def _time_left(self, obs):
        return self.budget - obs["t"]

    def _start_probe(self, name, obs, scores=None):
        self.probes_run.append(name)
        self.events.append({"t": obs["t"], "event": "probe_start", "probe": name, "scores": scores})
        self.seg = ProbeSegment(PROBE_LIBRARY[name], self.info["ctrl_dt"], self.gp)
        self.state = "probe"

    def _start_retry(self, corr: Correction | None, obs, why=""):
        if corr is None:
            self.state = "aborted"
            self.events.append({"t": obs["t"], "event": "abort", "reason": why})
            return
        self.correction = corr
        self.events.append({"t": obs["t"], "event": "retry", "correction": corr.__dict__})
        self.retry = CorrectedPolicy(self.info["ctrl_dt"], corr)
        self.retry.reset(obs, self.info["block_half_height"])
        self.attempt = 1
        self.state = "retry"

    def _can_probe(self, name, obs):
        return (len(self.probes_run) < self.p.get("max_probes", 3) and
                self._time_left(obs) >= PROBE_LIBRARY[name].nominal_time + RETRY_TIME)

    def _deliberate(self, obs):
        mode = self.mode
        if mode == "B_fixed":
            return self._start_retry(Correction(self.p["fixed_grip"], self.p["fixed_load"], "fixed",
                                                "fixed correction (calibrated on dev)"), obs)
        if mode == "F_oracle":
            return self._start_retry(oracle_correction(self.truth, self.sm, self.info), obs)
        if mode == "G_sysid":
            if not self.probes_run:
                return self._start_probe("weigh_firm", obs)
            y = self._last_probe_obs
            spec = PROBE_LIBRARY["weigh_firm"]
            if y.get("reflex") or not np.isfinite(y.get("force", np.nan)):
                m_hat = spec.load + 18.0 / G
            else:
                m_hat = spec.load + y["force"] / G          # quasi-static least squares over the hold window
            self.decision_info = {"m_hat": m_hat}
            return self._start_retry(Correction(F_SAFE_MAX, float(np.clip(m_hat, 0.0, L_MAX)), "sysid",
                                                f"payload ID m_hat={m_hat:.2f} kg, max safe grip"), obs)
        # Bayesian modes
        if self.belief is None:
            self.belief = Belief(self.model, self.model.exp, self.p.get("temperature", 1.0))
            self.belief.update("passive", passive_features(self.monitor))
        corr, info = choose_correction(self.belief, self.sm, self.p.get("abort_below", 0.1))
        best_es = max(info["expected_success"].values())
        self.decision_info = info
        if mode == "D_passive":
            return self._start_retry(corr, obs, "no correction expected to succeed")
        if mode == "E_fixedprobe":
            name = self.p["fixed_probe"]
            if not self.probes_run and self._can_probe(name, obs):
                return self._start_probe(name, obs)
            return self._start_retry(corr, obs, "no correction expected to succeed")
        # active / random: sequential probing with a stopping rule
        stop_es = self.p.get("stop_expected_success", 0.9)
        if best_es >= stop_es:
            return self._start_retry(corr, obs, "")
        if mode == "C_random":
            cands = [n for n in PROBE_LIBRARY if self._can_probe(n, obs)]
            if cands:
                return self._start_probe(str(self.rng.choice(cands)), obs)
            return self._start_retry(corr, obs, "no correction expected to succeed")
        if mode == "E_active":
            name, sc = self.selector.select(self.belief, self.rng)
            ok = {n: v for n, v in sc.items() if self._can_probe(n, obs)}
            if ok:
                name = max(ok, key=lambda k: ok[k]["score"])
                if ok[name]["score"] > self.p.get("min_score", 0.0):
                    return self._start_probe(name, obs, {k: round(v["score"], 4) for k, v in sc.items()})
            return self._start_retry(corr, obs, "no correction expected to succeed")
        raise ValueError(mode)

    def summary(self):
        out = {**monitor_summary(self.monitor), "n_probes": len(self.probes_run), "probes": "|".join(self.probes_run),
               "aborted": self.state == "aborted",
               "corr_grip": self.correction.grip_force if self.correction else None,
               "corr_load": self.correction.load if self.correction else None,
               "corr_label": self.correction.label if self.correction else None}
        if self.belief is not None:
            hp = self.belief.hyp_probs()
            out.update({f"p_{h}": v for h, v in hp.items()})
            out["map_hyp"] = max(hp, key=hp.get)
            out.update(self.belief.estimates())
            out["belief_history"] = self.belief.history
        if self.decision_info.get("expected_success"):
            out["pred_success"] = max(self.decision_info["expected_success"].values())
        out["events"] = self.events
        return out


def oracle_correction(truth: dict, sm, info) -> Correction:
    """Cause-specific rule with the true parameters (same rule family as the Bayesian corrector)."""
    m, mu = truth["mass"], truth["friction"]
    from .conditions import load_experiments, region_label
    h = region_label(m, mu, load_experiments())
    if h == "H4":
        return Correction(F_MIN, 0.5, "oracle_H4", "oracle: nominal")
    L = 0.5 if h == "H2" else float(np.clip(m, 0, L_MAX))
    F = float(np.clip(required_grip(max(m, 0.5) if h == "H2" else m, mu, sm), F_MIN, F_SAFE_MAX))
    return Correction(F, L, f"oracle_{h}", "oracle")
