"""Minimal end-to-end smoke test: build the FR3 scene, run the frozen policy once per
condition, and print outcomes. Usage: .venv/bin/python scripts/smoke_test.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import mujoco  # noqa: E402

from src.base_policy import policy_checksum  # noqa: E402
from src.environment import FR3LiftEnv  # noqa: E402
from src.evaluation import FrozenOnlyAgent, env_info, run_episode  # noqa: E402

env = FR3LiftEnv()
print(f"MuJoCo {mujoco.__version__} | nq={env.model.nq} nu={env.model.nu} dt={env.dt} | policy {policy_checksum()}")
for name, m, mu in [("nominal", 0.5, 0.8), ("heavy", 1.35, 0.8), ("slippery", 0.5, 0.25), ("both", 1.35, 0.25)]:
    r = run_episode(env, FrozenOnlyAgent(env_info(env)), m, mu, seed=0)
    print(f"{name:9s} m={m:<5} mu={mu:<5} success={r['success']!s:5} mode={r['failure_mode']:8s} "
          f"height_err={r['height_error']*1000:6.1f} mm  sim={r['sim_time']:.1f}s wall={r['wall_time']:.2f}s")
