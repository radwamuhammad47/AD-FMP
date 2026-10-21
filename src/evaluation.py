"""Episode runner, ground-truth success criterion and summary statistics.

Agents only ever receive ``env.observe()``. Ground truth (true mass/friction, object height,
contact force) is read here, for evaluation only.
"""
from __future__ import annotations

import math
import time

import numpy as np
import pandas as pd

from .base_policy import FrozenLiftPolicy, apply_action, policy_checksum


class FrozenOnlyAgent:
    """Method A: the frozen policy, unmodified, without monitoring or correction."""
    name = "A_frozen"

    def __init__(self, env_info: dict):
        self.info = env_info
        self.policy = FrozenLiftPolicy(env_info["ctrl_dt"])
        self.attempt = 0
        self.events: list[dict] = []

    def reset(self, obs: dict):
        self.policy.reset(obs, self.info["block_half_height"])

    def act(self, obs: dict):
        return self.policy.act(obs)

    @property
    def done(self) -> bool:
        return self.policy.done


def env_info(env) -> dict:
    """Public, non-hidden facts about the task an agent may use."""
    return {"ctrl_dt": env.ctrl_dt, "block_half_height": env.cfg["block"]["half_size"][2],
            "cfg": env.cfg}


def run_episode(env, agent, mass: float, friction: float, seed: int, keep_trace: bool = False) -> dict:
    rng = np.random.default_rng(seed)
    obs = env.reset(mass, friction, rng)
    agent.reset(obs)
    task = env.cfg["task"]
    rows = []
    wall = time.time()
    a = None
    while not agent.done and env.t < task["time_budget"]:
        a = agent.act(obs)
        apply_action(env, a)
        env.step()
        obs = env.observe()
        rows.append((env.t, getattr(agent, "attempt", 0), a.phase, env.object_height(),
                     float(env.data.site_xpos[env.tcp_sid][2]), float(a.target_pos[2]),
                     float(obs["f_ext"][2]), env.state.grip_force if env.state.grip_mode == "grasp" else 0.0,
                     env.state.load_mass, bool(obs["reflex"]), env.contact_grip_force()))
    trace = pd.DataFrame(rows, columns=["t", "attempt", "phase", "obj_h", "tcp_z", "target_z", "f_ext_z",
                                        "grip_cmd", "load_cfg", "reflex", "contact_force"])
    res = task_success(trace, env, agent)
    # harmful-event bookkeeping: a drop = the object, after being lifted > 5 cm, slips > 2 cm relative
    # to the fingers (an intentional set-down moves object and fingers together and is not a drop)
    drop = False
    for _, g in trace.groupby("attempt"):
        if len(g) and g.obj_h.max() > 0.05:
            k = int(np.argmax(g.obj_h.values))
            rel = (g.tcp_z.values - g.obj_h.values)[k:]
            drop = drop or bool((rel - rel[0] > 0.02).any())
    res["drop_from_height"] = drop
    res.update({"method": agent.name, "seed": seed, "mass": mass, "friction": friction,
                "policy_checksum": policy_checksum(), "sim_time": env.t, "wall_time": time.time() - wall,
                "n_attempts": getattr(agent, "attempt", 0) + 1, "peak_contact_force": env.stats["peak_grip_force"],
                "peak_ext_force": env.stats["peak_ext_force"], "damaged": env.stats["damaged"],
                "reflex_events": env.stats["reflex_events"],
                "harmful": bool(env.stats["damaged"] or drop or env.stats["reflex_events"] > 0),
                "workspace_violation": env.stats["workspace_violation"]})
    if hasattr(agent, "summary"):
        res.update(agent.summary())
    if keep_trace:
        res["trace"] = trace
    return res


def task_success(trace: pd.DataFrame, env, agent) -> dict:
    task = env.cfg["task"]
    out = {"completed": bool(agent.done), "final_reflex": bool(env.state.reflex)}
    final = trace[(trace.attempt == trace.attempt.max()) & (trace.phase == "hold")] if len(trace) else trace
    win = final[final.t >= final.t.max() - task["hold_window"]] if len(final) else final
    if len(win) == 0:
        out.update({"height_error": math.nan, "height_ok": False})
    else:
        err = float(np.max(np.abs(win.obj_h - task["target_height"])))
        out.update({"height_error": err, "height_ok": err <= task["height_tolerance"]})
    out["success"] = bool(out["completed"] and out["height_ok"] and not out["final_reflex"]
                          and not env.stats["damaged"] and env.t <= task["time_budget"])
    # failure mode label (evaluation only)
    if out["success"]:
        mode = "success"
    elif env.stats["damaged"]:
        mode = "damage"
    elif out["final_reflex"]:
        mode = "reflex"
    elif not out["completed"]:
        mode = "timeout"
    elif len(win) and float(win.obj_h.mean()) < 0.05:
        mode = "drop"
    else:
        mode = "height"
    out["failure_mode"] = mode
    return out


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))
