"""Safe diagnostic probes and the post-alarm safe stop.

Every segment is a scripted action sequence that starts with the block resting on the table
between open fingers (or held right after an alarm) and ends in that same state: block on
the table, fingers open, TCP re-centred on the observed block pose. Lifts are at most 1.5 cm,
grip forces stay below the object's 40 N damage limit, and all motion goes through the robot's
workspace/speed limits and collision reflex (safety overrides always take precedence).

Features are computed only from observations and the segment's own commands.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .base_policy import Action, _min_jerk

G = 9.81


@dataclass(frozen=True)
class ProbeSpec:
    name: str
    grip_force: float          # N per finger during the probe
    load: float                # kg configured payload during the probe
    lift_dz: float = 0.015     # m (0 = no lift)
    lift_T: float = 0.6        # s
    hold_T: float = 0.6        # s (measurement window = last hold_T - 0.2 s)
    ramp_rate: float = 0.0     # N/s grip ramp-down during hold (0 = none)
    ramp_floor: float = 2.0    # N
    description: str = ""

    @property
    def nominal_time(self) -> float:
        """Scripted duration (s): grasp 0.7 + lift + hold + ramp + lower 1.1 + open 0.4 + recentre 0.5."""
        ramp = (self.grip_force - self.ramp_floor) / self.ramp_rate if self.ramp_rate > 0 else 0.0
        lift = (self.lift_T + 1.1) if self.lift_dz > 0 else 1.1
        return 0.7 + lift + self.hold_T + ramp + 0.4 + 0.5


PROBE_LIBRARY: dict[str, ProbeSpec] = {p.name: p for p in [
    ProbeSpec("weigh_firm", 30.0, 0.5, description="firm grip micro-lift, nominal load: weighs the object"),
    ProbeSpec("weigh_firm_heavyload", 30.0, 1.4,
              description="as weigh_firm but with configured load 1.4 kg (less sag if heavy; over-lift if light)"),
    ProbeSpec("weigh_mid", 15.0, 0.5, description="medium grip micro-lift"),
    ProbeSpec("relift_nominal", 8.0, 0.5, description="repeat the policy's grip on a micro-lift"),
    ProbeSpec("slip_ramp", 30.0, 0.5, hold_T=0.6, ramp_rate=20.0,
              description="firm micro-lift, then ramp grip down until slip: slip-onset force ~ m/mu"),
    ProbeSpec("squeeze_only", 30.0, 0.0, lift_dz=0.0, hold_T=0.6,
              description="grip without lifting (control probe: expected to carry no m/mu information)"),
    # fragile-object variants (object grip limit 20 N -> probe grip <= 18 N)
    ProbeSpec("weigh_18", 18.0, 0.5, description="fragile: 18 N micro-lift, nominal load"),
    ProbeSpec("weigh_18_heavyload", 18.0, 1.4, description="fragile: 18 N micro-lift, load 1.4 kg"),
    ProbeSpec("slip_ramp_18", 18.0, 0.5, hold_T=0.6, ramp_rate=20.0, description="fragile: ramp from 18 N"),
    ProbeSpec("squeeze_18", 18.0, 0.0, lift_dz=0.0, hold_T=0.6, description="fragile: control probe"),
]}
ROBUST_PROBES = ["weigh_firm", "weigh_firm_heavyload", "weigh_mid", "relift_nominal", "slip_ramp", "squeeze_only"]
FRAGILE_PROBES = ["weigh_18", "weigh_18_heavyload", "weigh_mid", "relift_nominal", "slip_ramp_18", "squeeze_18"]

FEATURE_NAMES = ("d_obj", "slip", "force", "track", "f_slip")
LOWER_T = 1.0        # s, gentle set-down (0.5 s gave ~20 N impact transients with 1.35 kg blocks)
RELEASE_DZ = 0.002   # m, release the block from 2 mm above its resting grasp height
SLIP_AVG = 5         # samples (50 ms) moving average of relative slip during the grip ramp
SLIP_DETECT = 0.0025 # m, slip-onset threshold (single 1 mm-noise samples fired on noise)


class Segment:
    """Base class: runs a list of (phase, duration, fn(t, obs) -> Action) steps."""

    def __init__(self, ctrl_dt: float, grasp_pose: dict):
        self.dt = ctrl_dt
        self.gp = dict(grasp_pose)      # x, y, z, yaw of the grasp (TCP)
        self.k = 0
        self.done = False
        self.reflex_seen = False
        self.log: list[dict] = []

    def _pos(self, dz=0.0):
        return np.array([self.gp["x"], self.gp["y"], self.gp["z"] + dz])


class SafeStop(Segment):
    """After an alarm: freeze, recover from reflex if needed, lower to the grasp height,
    open, and re-centre on the observed object."""

    def __init__(self, ctrl_dt, grasp_pose, obs, grip_force):
        super().__init__(ctrl_dt, grasp_pose)
        self.hold_pos = np.array(obs["ee_target"], float)
        self.F = grip_force
        self.phase = "s_freeze"
        self.t = 0.0

    def act(self, obs):
        info = {}
        if obs["reflex"]:
            self.reflex_seen = self.reflex_seen or self.t > 0      # ignore a reflex latched before this segment
            info["clear_reflex"] = True
        t = self.t
        if self.phase == "s_freeze":
            a = Action(self.hold_pos, self.gp["yaw"], "grasp", grip_force=self.F)
            if t >= 0.2:
                self.phase, self.t, self.p0 = "s_lower", 0.0, np.array(obs["ee_target"], float)
        elif self.phase == "s_lower":
            s = _min_jerk(t / LOWER_T)
            a = Action(self.p0 + s * (self._pos(RELEASE_DZ) - self.p0), self.gp["yaw"], "grasp", grip_force=self.F)
            if t >= LOWER_T + 0.1:
                self.phase, self.t = "s_open", 0.0
        elif self.phase == "s_open":
            a = Action(self._pos(), self.gp["yaw"], "move", grip_width=0.08)
            if t >= 0.4:
                self.phase, self.t = "s_recentre", 0.0
                self.p0 = self._pos()
                self.gp.update(x=float(obs["obj_pos"][0]), y=float(obs["obj_pos"][1]), yaw=float(obs["obj_yaw"]))
        else:
            s = _min_jerk(t / 0.4)
            a = Action(self.p0 + s * (self._pos() - self.p0), self.gp["yaw"], "move", grip_width=0.08)
            if t >= 0.5:
                self.done = True
        a.load_mass = 0.0 if self.phase in ("s_open", "s_recentre") else None
        a.phase, a.info = self.phase, info
        self.t += self.dt
        return a


class ProbeSegment(Segment):
    def __init__(self, spec: ProbeSpec, ctrl_dt: float, grasp_pose: dict):
        super().__init__(ctrl_dt, grasp_pose)
        self.spec = spec
        self.phase = "p_grasp"
        self.t = 0.0
        self.F = spec.grip_force
        self.ref = None
        self.samples = []
        self.f_slip = None
        self.end_obs = None

    def act(self, obs):
        sp, t, info = self.spec, self.t, {}
        if obs["reflex"]:
            info["clear_reflex"] = True
        if obs["reflex"] and (self.phase != "p_grasp" or self.t > 0):
            self.reflex_seen = True
            if self.phase in ("p_lift", "p_hold", "p_ramp"):
                self.phase, self.t = "p_lower", 0.0         # safety first: abort measurement, lower
                self.p0 = np.array(obs["ee_target"], float)
                t = 0.0
        load = None
        if self.phase == "p_grasp":
            a = Action(self._pos(), self.gp["yaw"], "grasp", grip_force=self.F)
            if t >= 0.7:
                self.ref = {"tcp_z0": float(obs["ee_pos"][2]), "obj_z0": float(obs["obj_pos"][2])}
                self.phase, self.t = ("p_lift" if sp.lift_dz > 0 else "p_hold"), 0.0
                load = sp.load
        elif self.phase == "p_lift":
            s = _min_jerk(t / sp.lift_T)
            a = Action(self._pos(s * sp.lift_dz), self.gp["yaw"], "grasp", grip_force=self.F)
            if t >= sp.lift_T + 0.0:
                self.phase, self.t = "p_hold", 0.0
        elif self.phase == "p_hold":
            a = Action(self._pos(sp.lift_dz), self.gp["yaw"], "grasp", grip_force=self.F)
            if t >= 0.2:
                self._sample(obs)
            if t >= sp.hold_T:
                self.end_obs = self._snapshot()
                if sp.ramp_rate > 0:
                    self.phase, self.t = "p_ramp", 0.0
                    self.ramp_ref = float(np.mean([x[2] for x in self.samples[-10:]]))
                    self.ramp_buf = []
                else:
                    self.phase, self.t, self.p0 = "p_lower", 0.0, np.array(obs["ee_target"], float)
        elif self.phase == "p_ramp":
            self.F = max(sp.ramp_floor, self.F - sp.ramp_rate * self.dt)
            a = Action(self._pos(sp.lift_dz), self.gp["yaw"], "grasp", grip_force=self.F)
            self.ramp_buf = (self.ramp_buf + [self._rel(obs)])[-SLIP_AVG:]
            if np.mean(self.ramp_buf) - self.ramp_ref > SLIP_DETECT or self.F <= sp.ramp_floor:
                self.f_slip = self.F
                self.F = sp.grip_force                                   # re-grip to catch the object
                self.phase, self.t, self.p0 = "p_lower", 0.0, np.array(obs["ee_target"], float)
        elif self.phase == "p_lower":
            s = _min_jerk(t / LOWER_T)
            a = Action(self.p0 + s * (self._pos(RELEASE_DZ) - self.p0), self.gp["yaw"], "grasp", grip_force=self.F)
            if t >= LOWER_T + 0.1:
                self.phase, self.t = "p_open", 0.0
        elif self.phase == "p_open":
            a = Action(self._pos(), self.gp["yaw"], "move", grip_width=0.08)
            if t >= 0.4:
                self.phase, self.t, self.p0 = "p_recentre", 0.0, self._pos()
                self.gp.update(x=float(obs["obj_pos"][0]), y=float(obs["obj_pos"][1]), yaw=float(obs["obj_yaw"]))
                load = 0.0
        else:
            s = _min_jerk(t / 0.4)
            a = Action(self.p0 + s * (self._pos() - self.p0), self.gp["yaw"], "move", grip_width=0.08)
            if t >= 0.5:
                self.done = True
        a.load_mass = load
        a.phase, a.info = f"probe:{sp.name}:{self.phase}", info
        self.t += self.dt
        return a

    def _rel(self, obs):
        return (obs["ee_pos"][2] - self.ref["tcp_z0"]) - (obs["obj_pos"][2] - self.ref["obj_z0"])

    def _snapshot(self):
        s = np.array(self.samples)
        return {"d_obj": float(s[:, 3].mean()), "slip": float(s[:, 2].mean())}

    def _sample(self, obs):
        self.samples.append((float(obs["f_ext"][2]), float(obs["ee_target"][2] - obs["ee_pos"][2]),
                             float(self._rel(obs)), float(obs["obj_pos"][2] - self.ref["obj_z0"])))

    def features(self) -> dict:
        """Observation vector of this probe. NaN where not measured (e.g. after a reflex)."""
        f = {k: np.nan for k in FEATURE_NAMES}
        f["reflex"] = bool(self.reflex_seen)
        if self.end_obs is not None and not self.reflex_seen:
            f.update(self.end_obs)
            s = np.array(self.samples)
            f["force"], f["track"] = float(s[:, 0].mean()), float(s[:, 1].mean())   # window means
            if self.spec.ramp_rate > 0 and self.f_slip is not None:
                f["f_slip"] = float(self.f_slip)
        return f


def passive_features(monitor) -> dict:
    """Observation vector from the frozen policy's own (failed) attempt, up to the alarm:
    averages of the monitor residuals over the last 50 ms before the alarm."""
    h = monitor.history
    f = {k: np.nan for k in FEATURE_NAMES}
    f["reflex"] = False
    if not h or not monitor.alarm:
        return f
    win = [x for x in h if x["t"] > monitor.alarm_t - 0.05 + 1e-9 and x["t"] <= monitor.alarm_t]
    f["slip"] = float(np.mean([x["r_slip"] for x in win]))
    f["force"] = float(np.mean([x["r_force"] for x in win]))
    f["track"] = float(np.mean([x["r_track"] for x in win]))
    f["d_obj"] = float(np.mean([x["r_dobj"] for x in win]))
    f["alarm_delay"] = float(monitor.alarm_t - monitor.ref["t0"])
    return f
