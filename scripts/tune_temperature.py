"""Choose the likelihood temperature T on dev by replaying the recorded observations of every
belief update (no re-simulation). Metric: multi-class Brier score of the final hypothesis
probabilities against the true region, over all alarmed dev episodes."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
from src.conditions import load_experiments, region_label
from src.diagnosis import HYPS, Belief, ObservationModel
EXP = load_experiments(); OM = ObservationModel(EXP)
src = sys.argv[1] if len(sys.argv) > 1 else "results/tuning/calib_T1"
ep = pd.read_csv(f"{src}/episodes.csv")
rows = [json.loads(l) for l in open(f"{src}/details.jsonl")]
res = {}
for T in [0.75, 1.0, 1.5, 2.0, 3.0, 4.0]:
    br, nll, acc = [], [], []
    for d in rows:
        hist = d.get("belief_history")
        if not hist:
            continue
        r = ep[(ep.method == d["method"]) & (ep.condition == d["condition"]) & (ep.seed == d["seed"])].iloc[0]
        b = Belief(OM, EXP, T)
        for h in hist[1:]:
            b.update(h["segment"], {k: (np.nan if v is None else v) for k, v in h["obs"].items()})
        hp = b.hyp_probs(); truth = region_label(r.mass, r.friction, EXP)
        y = np.array([h == truth for h in HYPS], float); p = np.array([hp[h] for h in HYPS])
        br.append(((p - y) ** 2).sum()); nll.append(-np.log(max(hp[truth], 1e-12))); acc.append(max(hp, key=hp.get) == truth)
    res[T] = {"brier": float(np.mean(br)), "nll": float(np.mean(nll)), "acc": float(np.mean(acc)), "n": len(br)}
    print(T, {k: round(v, 4) for k, v in res[T].items()})
best = min(res, key=lambda t: res[t]["brier"])
json.dump({"chosen_T": best, "results": {str(k): v for k, v in res.items()}}, open("results/tuning/temperature.json", "w"), indent=1)
print("chosen T =", best)
