"""Milestone 2: calibrate the outcome monitor on nominal episodes, then measure the false-alarm
rate on held-out nominal seeds and the detection rate/latency on changed conditions.
Writes results/monitor/{calibration.json, detection.csv, summary.json}."""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
from src.agents import MonitoredFrozenAgent
from src.conditions import load_experiments, region_label, sample_condition, seed_range
from src.environment import FR3LiftEnv
from src.evaluation import env_info, run_episode, wilson_ci
from src.outcome_monitor import FEATURES, MonitorCalibration, calibrate

EXP = load_experiments()
OUT = "results/monitor"
os.makedirs(OUT, exist_ok=True)
FEATS = tuple(sys.argv[1].split(",")) if len(sys.argv) > 1 else FEATURES
TAG = "" if FEATS == FEATURES else "_" + "-".join(FEATS)


def collect(args):
    seed, ranges, cal_json = args
    env = FR3LiftEnv()
    m, mu = sample_condition(ranges, seed)
    cal = MonitorCalibration.from_json(cal_json) if cal_json else None
    ag = MonitoredFrozenAgent(env_info(env), cal, FEATS)
    r = run_episode(env, ag, m, mu, seed)
    hist = [{"dt": h["t"] - ag.monitor.ref["t0"], **{k: v for k, v in h.items() if k.startswith("r_")}}
            for h in ag.monitor.history] if ag.monitor.ref else []
    return r, hist


if __name__ == "__main__":
    mc = EXP["monitor"]
    nom = EXP["conditions"]["dev"]["H4_nominal"]
    with Pool(22) as p:
        runs = p.map(collect, [(s, nom, None) for s in seed_range(EXP, "monitor_calibration")])
    cal, diag = calibrate([h for _, h in runs], mc["bin_dt"], mc["duration"], mc["persistence"],
                          mc["target_false_alarm_rate"], mc["std_floor"], FEATS)
    open(f"{OUT}/calibration{TAG}.json", "w").write(cal.to_json())
    print(f"features={FEATS} threshold={cal.threshold:.2f} (calibration episodes={len(runs)}, "
          f"nominal success={np.mean([r['success'] for r, _ in runs]):.3f})")
    jobs = [(s, nom, cal.to_json()) for s in seed_range(EXP, "monitor_validation")]
    conds = {**{f"dev_{k}": v for k, v in EXP["conditions"]["dev"].items() if k != "H4_nominal"},
             **{f"unseen_{k}": v for k, v in EXP["conditions"]["unseen"].items()}}
    labels = ["val_H4_nominal"] * len(jobs)
    for name, rg in conds.items():
        new = [(s, rg, cal.to_json()) for s in range(4000, 4100)]
        jobs += new; labels += [name] * len(new)
    with Pool(22) as p:
        res = p.map(collect, jobs)
    rows = []
    for lab, (r, _) in zip(labels, res):
        rows.append({"condition": lab, "seed": r["seed"], "mass": r["mass"], "friction": r["friction"],
                     "region": region_label(r["mass"], r["friction"], EXP), "alarm": r["alarm"],
                     "alarm_delay": r["alarm_delay"], "alarm_feature": r["alarm_feature"], "frozen_success": r["success"], "failure_mode": r["failure_mode"]})
    df = pd.DataFrame(rows); df.to_csv(f"{OUT}/detection{TAG}.csv", index=False)
    summ = {}
    for lab, g in df.groupby("condition", sort=False):
        k, n = int(g.alarm.sum()), len(g)
        lo, hi = wilson_ci(k, n)
        summ[lab] = {"n": n, "alarm_rate": k / n, "ci95": [lo, hi], "frozen_success": float(g.frozen_success.mean()),
                     "median_delay_s": float(g.alarm_delay.dropna().median()) if k else None,
                     "alarm_rate_when_frozen_fails": float(g[~g.frozen_success].alarm.mean()) if (~g.frozen_success).any() else None}
        print(f"{lab:22s} n={n:3d} alarm={k/n:.3f} [{lo:.3f},{hi:.3f}] frozen_success={g.frozen_success.mean():.2f} "
              f"median_delay={summ[lab]['median_delay_s']}")
    json.dump({"features": FEATS, "threshold": cal.threshold, "conditions": summ}, open(f"{OUT}/summary{TAG}.json", "w"), indent=1)
