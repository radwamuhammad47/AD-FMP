"""Active probe selection.

score(probe) = EIG(H; y_probe) - lambda_time * T_probe - lambda_risk * risk - lambda_disruption * disruption

* EIG: mutual information between the hypothesis H in {H1..H4} and the probe observation y,
  under the current belief and the calibrated observation model. Monte Carlo estimate:
  draw theta_k ~ posterior, y_k ~ p(y | theta_k, probe), then EIG = H[p(H)] - mean_k H[p(H | y_k)].
* T_probe: scripted probe duration (s).
* risk: model-predicted probability of a collision reflex during the probe. Grip forces are
  below the damage limit by construction, so the damage risk is 0.
* disruption: 1 for probes that deliberately let the object slip (slip_ramp), else 0.

The "voi" objective (ablation 9) replaces EIG with the expected gain in the best correction's
success probability: E_y[max_c E[S | c, post_y]] - max_c E[S | c, post].
"""
from __future__ import annotations

import numpy as np

from .action_corrector import expected_success, hypothesis_corrections
from .diagnosis import Belief
from .probes import PROBE_LIBRARY, ROBUST_PROBES


def _hyp_entropy(post: np.ndarray, masks: dict) -> float:
    v = np.array([post[mk].sum() for mk in masks.values()])
    v = v[v > 0]
    return float(-(v * np.log(v)).sum())


class ProbeSelector:
    def __init__(self, model, sm, lambdas: dict, n_mc: int = 128, objective: str = "eig",
                 probes: list[str] | None = None, f_max: float = 35.0):
        self.model, self.sm, self.lam, self.f_max = model, sm, lambdas, f_max
        self.n_mc, self.objective = n_mc, objective
        self.probes = probes or list(ROBUST_PROBES)

    def _posteriors(self, belief: Belief, seg: str, rng):
        post = belief.post.ravel()
        idx = rng.choice(post.size, size=self.n_mc, p=post)
        ys = self.model.sample(seg, idx, rng)
        base = belief.logp
        outs = []
        for y in ys:
            lp = base + self.model.loglik(seg, y, belief.T)
            p = np.exp(lp - lp.max())
            outs.append(p / p.sum())
        return outs

    def eig(self, belief: Belief, seg: str, rng) -> float:
        h0 = _hyp_entropy(belief.post, belief.masks)
        hs = [_hyp_entropy(p, belief.masks) for p in self._posteriors(belief, seg, rng)]
        return float(h0 - np.mean(hs))

    def voi(self, belief: Belief, seg: str, rng) -> float:
        cands = hypothesis_corrections(belief, self.sm, f_max=self.f_max)
        now = max(expected_success(belief, self.sm, c) for c in cands.values())
        gains = []
        for p in self._posteriors(belief, seg, rng):
            # corrections re-derived under the hypothetical posterior
            cs = hypothesis_corrections(belief, self.sm, post=p, f_max=self.f_max)
            gains.append(max(expected_success(belief, self.sm, c, post=p) for c in cs.values()))
        return float(np.mean(gains) - now)

    def risk(self, belief: Belief, seg: str) -> float:
        tab = self.model.tables[seg]
        return float((belief.post * tab["p"]["reflex"]).sum()) if "reflex" in tab["p"] else 0.0

    def scores(self, belief: Belief, rng) -> dict:
        out = {}
        for name in self.probes:
            spec = PROBE_LIBRARY[name]
            gain = self.eig(belief, name, rng) if self.objective == "eig" else self.voi(belief, name, rng)
            disruption = 1.0 if spec.ramp_rate > 0 else 0.0
            risk = self.risk(belief, name)
            s = (gain - self.lam["time"] * spec.nominal_time - self.lam["risk"] * risk
                 - self.lam["disruption"] * disruption)
            out[name] = {"score": s, "gain": gain, "time": spec.nominal_time, "risk": risk, "disruption": disruption}
        return out

    def select(self, belief: Belief, rng) -> tuple[str, dict]:
        sc = self.scores(belief, rng)
        best = max(sc, key=lambda k: sc[k]["score"])
        return best, sc
