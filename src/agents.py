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
