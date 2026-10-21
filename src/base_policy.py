"""Frozen nominal base policy: scripted pick-and-lift for the FR3 lift task.

The policy maps observations to actions. Its parameters are frozen constants. They are
hashed together with this file's source, and the checksum is logged with every episode.
Nothing in AD-FMP may change them. Corrections are applied by an external layer to the
*actions* the policy emits (see action_corrector.py).
"""
from __future__ import annotations

import hashlib
import inspect
import json
from dataclasses import dataclass, field, replace

import numpy as np

FROZEN_PARAMS = {
    "approach_clearance": 0.10,   # m above block top
    "grasp_tcp_offset": 0.0,      # m above block centre (palm clears block top by ~8 mm)
    "open_width": 0.08,           # m
    "grasp_force": 8.0,           # N per finger (nominal object needs ~3.1 N static)
    "load_mass": 0.5,             # kg configured payload (nominal object spec)
    "lift_height": 0.15,          # m
    "lift_duration": 1.5,         # s (min-jerk)
    "hold_duration": 2.0,         # s
    "settle_time": 0.3,           # s after grasp contact before lifting
    "move_duration": 1.0,         # s for approach / descent segments
}


@dataclass
class Action:
    target_pos: np.ndarray
    yaw: float
    grip_mode: str                 # "move" | "grasp"
    grip_width: float = 0.08
    grip_force: float = 0.0
    load_mass: float | None = None  # None = leave configured load unchanged
    phase: str = ""
    info: dict = field(default_factory=dict)

    def copy(self) -> "Action":
        return replace(self, target_pos=np.array(self.target_pos, float), info=dict(self.info))


def _min_jerk(s: float) -> float:
    s = min(max(s, 0.0), 1.0)
    return 10 * s ** 3 - 15 * s ** 4 + 6 * s ** 5


def policy_checksum() -> str:
    src = inspect.getsource(FrozenLiftPolicy) + inspect.getsource(_min_jerk)
    blob = src + json.dumps(FROZEN_PARAMS, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


class FrozenLiftPolicy:
    """Time-indexed state machine. ``reset`` reads the object pose once (no hidden info)."""

    PHASES = ("approach", "descend", "grasp", "lift", "hold", "done")

    def __init__(self, ctrl_dt: float):
        self.p = dict(FROZEN_PARAMS)
        self.dt = ctrl_dt
        self.checksum = policy_checksum()

    def reset(self, obs: dict, block_half_height: float):
        self.obj0 = np.array(obs["obj_pos"], float)
        self.yaw = float(obs["obj_yaw"])
        self.start = np.array(obs["ee_pos"], float)
        self.hh = block_half_height
        self.k = 0
        self.phase = "approach"
        self.phase_k = 0
        self.grasp_z = self.obj0[2] + self.p["grasp_tcp_offset"]

    def _next(self, phase: str):
        self.phase, self.phase_k = phase, 0

    def act(self, obs: dict) -> Action:
        p, t = self.p, self.phase_k * self.dt
        cur = self.phase
        above = np.array([self.obj0[0], self.obj0[1], self.obj0[2] + self.hh + p["approach_clearance"]])
        grasp = np.array([self.obj0[0], self.obj0[1], self.grasp_z])
        if self.phase == "approach":
            s = _min_jerk(t / p["move_duration"])
            a = Action(self.start + s * (above - self.start), self.yaw, "move", p["open_width"])
            if t >= p["move_duration"]:
                self._next("descend")
        elif self.phase == "descend":
            s = _min_jerk(t / p["move_duration"])
            a = Action(above + s * (grasp - above), self.yaw, "move", p["open_width"])
            if t >= p["move_duration"] + 0.2:
                self._next("grasp")
        elif self.phase == "grasp":
            a = Action(grasp, self.yaw, "grasp", grip_force=p["grasp_force"])
            # wait for the fingers to stop closing, then settle
            if t >= 0.4 and obs["width"] < p["open_width"] - 0.01 and t >= 0.4 + p["settle_time"]:
                self._next("lift")
                a.load_mass = p["load_mass"]
        elif self.phase == "lift":
            s = _min_jerk(t / p["lift_duration"])
            a = Action(grasp + np.array([0, 0, s * p["lift_height"]]), self.yaw, "grasp",
                       grip_force=p["grasp_force"], load_mass=p["load_mass"])
            if t >= p["lift_duration"]:
                self._next("hold")
        elif self.phase == "hold":
            a = Action(grasp + np.array([0, 0, p["lift_height"]]), self.yaw, "grasp",
                       grip_force=p["grasp_force"], load_mass=p["load_mass"])
            if t >= p["hold_duration"]:
                self._next("done")
        else:
            a = Action(grasp + np.array([0, 0, p["lift_height"]]), self.yaw, "grasp",
                       grip_force=p["grasp_force"], load_mass=p["load_mass"])
        a.phase = cur
        self.phase_k += 1
        self.k += 1
        return a

    @property
    def done(self) -> bool:
        return self.phase == "done"


def apply_action(env, a: Action):
    """Send an Action to the simulated robot."""
    if a.info.get("clear_reflex"):
        env.clear_reflex()                      # like franka automaticErrorRecovery()
    env.set_target(a.target_pos, a.yaw)
    if a.grip_mode == "move":
        env.grip_move(a.grip_width)
    else:
        env.grip_grasp(a.grip_force)
    if a.load_mass is not None:
        env.set_load(a.load_mass)
