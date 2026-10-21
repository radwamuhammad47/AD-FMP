"""Choose the fixed correction (method B) on dev ranges using the calibrated success model.
Objective: mean expected success over the three changed dev conditions (equal weight)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from src.action_corrector import F_GRID, L_GRID, SuccessModel
from src.conditions import load_experiments
EXP = load_experiments(); sm = SuccessModel(); rng = np.random.default_rng(0)
f_max = float(sys.argv[1]) if len(sys.argv) > 1 else 35.0
tag = sys.argv[2] if len(sys.argv) > 2 else "robust"
best, table = None, []
for cond in ["H1_heavy", "H2_slippery", "H3_both"]:
    rg = EXP["conditions"]["dev"][cond]
    m = rng.uniform(*rg["mass"], 2000); mu = rng.uniform(*rg["friction"], 2000)
    table.append(np.array([[sm.prob(m, mu, F, L).mean() for L in L_GRID] for F in F_GRID[F_GRID <= f_max]]))
ES = np.mean(table, 0)
fi, li = np.unravel_index(np.argmax(ES), ES.shape)
F, L = float(F_GRID[F_GRID <= f_max][fi]), float(L_GRID[li])
per = {c: float(t[fi, li]) for c, t in zip(["H1", "H2", "H3"], table)}
out = {"fixed_grip": F, "fixed_load": L, "expected_success_mean": float(ES[fi, li]), "per_condition": per, "f_max": f_max}
json.dump(out, open(f"results/tuning/fixed_correction_{tag}.json", "w"), indent=1)
print(json.dumps(out, indent=1))
