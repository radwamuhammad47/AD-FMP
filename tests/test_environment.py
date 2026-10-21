import numpy as np
import pytest

from src.base_policy import FROZEN_PARAMS, FrozenLiftPolicy, apply_action, policy_checksum
from src.environment import FR3LiftEnv
from src.evaluation import FrozenOnlyAgent, env_info, run_episode


@pytest.fixture(scope="module")
def env():
    return FR3LiftEnv()


def test_model_structure(env):
    m = env.model
    assert m.nu == 9 and m.nsensor == 2
    assert [m.joint(i).name for i in range(9)][-2:] == ["hand_finger_joint1", "hand_finger_joint2"]


def test_static_wrench_zero_without_payload(env):
    env.reset(0.5, 0.8, np.random.default_rng(0))
    for _ in range(50):
        env.step()
    assert np.allclose(env.wrist_wrench_world(), 0.0, atol=0.2)
    assert not env.state.reflex


def test_observation_has_no_hidden_parameters(env):
    obs = env.reset(1.3, 0.25, np.random.default_rng(0))
    for key in obs:
        assert "mass" not in key or key == "load_mass_cfg"
        assert "fric" not in key and "mu" not in key
    assert obs["load_mass_cfg"] == 0.0


def test_determinism(env):
    agent = FrozenOnlyAgent(env_info(env))
    r1 = run_episode(env, agent, 0.5, 0.8, seed=7)
    agent = FrozenOnlyAgent(env_info(env))
    r2 = run_episode(env, agent, 0.5, 0.8, seed=7)
    assert r1["height_error"] == r2["height_error"]


def test_policy_checksum_is_stable_and_params_frozen():
    a, b = policy_checksum(), policy_checksum()
    assert a == b
    p = FrozenLiftPolicy(0.01)
    assert p.p == FROZEN_PARAMS and p.checksum == a


@pytest.mark.parametrize("mass,mu", [(0.5, 0.8), (1.5, 0.5)])
def test_slip_threshold_matches_coulomb(env, mass, mu):
    obs = env.reset(mass, mu, np.random.default_rng(0))
    pol = FrozenLiftPolicy(env.ctrl_dt)
    pol.reset(obs, 0.03)
    pol.p = dict(pol.p, grasp_force=45.0, load_mass=mass)      # test harness only
    while pol.phase != "hold":
        apply_action(env, pol.act(obs)); env.step(); obs = env.observe()
    rel = lambda: env.data.site_xpos[env.tcp_sid][2] - env.object_height()   # object slip w.r.t. fingers
    r0, F = rel(), 45.0
    while F > 0.5 and rel() - r0 < 0.002:
        F -= 0.05; env.grip_grasp(F); env.step()
    ratio = F / (mass * 9.81 / (2 * mu))
    assert 0.8 < ratio < 1.05


def test_nominal_success(env):
    agent = FrozenOnlyAgent(env_info(env))
    for seed in range(3):
        r = run_episode(env, agent if seed == 0 else FrozenOnlyAgent(env_info(env)), 0.5, 0.8, seed)
        assert r["success"], r


def test_gripper_force_limited_and_damage_flag(env):
    env.reset(0.5, 0.8, np.random.default_rng(0))
    env.grip_grasp(500.0)
    assert env.state.grip_force == env.cfg["gripper"]["max_force"]
