import numpy as np
import pytest

from src.action_corrector import CorrectedPolicy, Correction, SuccessModel, choose_correction
from src.base_policy import FROZEN_PARAMS, policy_checksum
from src.conditions import load_experiments
from src.diagnosis import Belief, ObservationModel


@pytest.fixture(scope="module")
def setup():
    exp = load_experiments()
    return exp, ObservationModel(exp), SuccessModel()


def _concentrate(b, m, mu):
    """Synthetic strong evidence at (m, mu): used only to test the decision layer."""
    b.logp = -((np.log(b.m.PM / m)) ** 2 + (np.log(b.m.PF / mu)) ** 2) / (2 * 0.03 ** 2)


def test_prior_and_hypothesis_probs_normalised(setup):
    exp, om, _ = setup
    b = Belief(om, exp)
    assert abs(b.post.sum() - 1) < 1e-9
    hp = b.hyp_probs()
    assert abs(sum(hp.values()) - 1) < 1e-9
    assert all(0.15 < v < 0.35 for v in hp.values())          # roughly equal prior over H1..H4


def test_weigh_probe_separates_h2_from_h3(setup):
    exp, om, _ = setup
    light, heavy = Belief(om, exp, 2.0), Belief(om, exp, 2.0)
    # 30 N micro-lift: held object reads (m - 0.5) g on the wrist; light slippery vs heavy slippery
    light.update("weigh_firm", {"reflex": False, "d_obj": 0.014, "force": 0.0})
    heavy.update("weigh_firm", {"reflex": False, "d_obj": 0.004, "force": 8.4})
    assert light.hyp_probs()["H2"] + light.hyp_probs()["H4"] > 0.9
    assert heavy.hyp_probs()["H1"] + heavy.hyp_probs()["H3"] > 0.9


def test_control_probe_is_uninformative(setup):
    exp, om, _ = setup
    b = Belief(om, exp, 2.0)
    before = b.hyp_probs()
    b.update("squeeze_only", {"reflex": False, "d_obj": 0.0, "force": 0.0})
    after = b.hyp_probs()
    assert max(abs(before[h] - after[h]) for h in before) < 0.1


def test_cause_specific_corrections(setup):
    exp, om, sm = setup
    b = Belief(om, exp); _concentrate(b, 0.5, 0.25)            # slippery only
    c, info = choose_correction(b, sm)
    assert info["chosen"] == "H2" and c.load == FROZEN_PARAMS["load_mass"] and c.grip_force > FROZEN_PARAMS["grasp_force"]
    b = Belief(om, exp); _concentrate(b, 1.35, 0.8)            # heavy only
    c, info = choose_correction(b, sm)
    assert info["chosen"] == "H1" and abs(c.load - 1.35) < 0.3
    b = Belief(om, exp); _concentrate(b, 1.9, 0.13)            # infeasible: needs > 35 N
    c, info = choose_correction(b, sm)
    assert c is None and info["chosen"] == "abort"


def test_corrected_policy_does_not_modify_frozen_policy():
    before = policy_checksum()
    cp = CorrectedPolicy(0.01, Correction(30.0, 1.2, "x"))
    assert cp.policy.p == FROZEN_PARAMS and policy_checksum() == before
