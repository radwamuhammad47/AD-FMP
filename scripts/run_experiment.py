"""Run methods x conditions x seeds. Writes per-episode CSV + JSONL (belief histories, events).

usage: run_experiment.py --split dev --conditions dev:H1_heavy,... --methods A_frozen,E_active --n 40
       [--methods-config configs/methods.yaml] [--override key=value ...] --out results/dev/pilot
"""
import argparse, json, os, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd, yaml
from src.action_corrector import SuccessModel
from src.agents import DiagnosticAgent
from src.base_policy import policy_checksum
from src.conditions import load_experiments, region_label, sample_condition, seed_range
from src.diagnosis import ObservationModel
from src.environment import FR3LiftEnv, load_config
from src.evaluation import FrozenOnlyAgent, env_info, run_episode
from src.outcome_monitor import MonitorCalibration
from src.probe_selector import ProbeSelector

EXP = load_experiments()
G_ = {}


def setup(mcfg_path, overrides, env_overrides):
    G_["mcfg"] = yaml.safe_load(open(mcfg_path))
    for kv in overrides:
        k, v = kv.split("=", 1)
        sect, key = k.split(".", 1)
        node = G_["mcfg"].setdefault(sect, {})
        *path, last = key.split(".")
        for p in path:
            node = node.setdefault(p, {})
        node[last] = yaml.safe_load(v)
    G_["cfg"] = load_config()
    for kv in env_overrides:
        k, v = kv.split("=", 1)
        sect, key = k.split(".", 1)
        G_["cfg"][sect][key] = yaml.safe_load(v)
    G_["models"], G_["cals"] = {}, {}
    G_["sm"] = SuccessModel()
    G_["sm"].p.update(G_["mcfg"]["common"].get("sm_override", {}))      # e.g. task tolerance in ablations


def get_model(params):
    key = (tuple(params.get("obs_raw") or ["results/obs_model/raw.csv"]), params.get("use_force", True))
    if key not in G_["models"]:
        G_["models"][key] = ObservationModel(EXP, raw_csv=list(key[0]), use_force=key[1])
    return G_["models"][key]


def get_cal(params):
    path = params.get("monitor_calibration", "results/monitor/calibration.json")
    if path not in G_["cals"]:
        G_["cals"][path] = MonitorCalibration.from_json(open(path).read())
    return G_["cals"][path]


def make_agent(method, env, truth, seed):
    mc = G_["mcfg"]
    info = env_info(env)
    if method == "A_frozen":
        return FrozenOnlyAgent(info)
    base = method.split("@")[0]                       # "E_active@tag" = variant with its own params section
    params = {**mc["common"], **mc.get(base, {}), **mc.get(method, {})}
    sel = None
    model = get_model(params)
    if base == "E_active":
        sel = ProbeSelector(model, G_["sm"], params["lambdas"], objective=params.get("objective", "eig"),
                            n_mc=params.get("n_mc", 128),
                            probes=params.get("probes"), f_max=params.get("f_max", 35.0))
    ag = DiagnosticAgent(info, base, get_cal(params), model, G_["sm"], sel, params, truth, seed)
    ag.name = method
    return ag


def job(args):
    method, cond, split_name, ranges, seed = args
    env = FR3LiftEnv(G_["cfg"])
    m, mu = sample_condition(ranges, seed)
    ag = make_agent(method, env, {"mass": m, "friction": mu}, seed)
    r = run_episode(env, ag, m, mu, seed)
    extra = {k: r.pop(k) for k in ("belief_history", "events") if k in r}
    r.update({"condition": cond, "split": split_name, "region": region_label(m, mu, EXP)})
    return r, {"method": method, "condition": cond, "seed": seed, **extra}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    ap.add_argument("--conditions", required=True)
    ap.add_argument("--methods", required=True)
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seed-offset", type=int, default=0)
    ap.add_argument("--methods-config", default="configs/methods.yaml")
    ap.add_argument("--override", nargs="*", default=[])
    ap.add_argument("--env-override", nargs="*", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--procs", type=int, default=22)
    a = ap.parse_args()
    seeds = list(seed_range(EXP, a.split))[a.seed_offset:a.seed_offset + a.n]
    assert len(seeds) == a.n, "not enough seeds in split"
    jobs = []
    for c in a.conditions.split(","):
        grp, name = c.split(":")
        rg = EXP["conditions"][grp][name]
        for meth in a.methods.split(","):
            jobs += [(meth, c, a.split, rg, s) for s in seeds]      # same seeds for every method
    os.makedirs(a.out, exist_ok=True)
    t0 = time.time()
    with Pool(a.procs, initializer=setup, initargs=(a.methods_config, a.override, a.env_override)) as p:
        res = p.map(job, jobs, chunksize=2)
    df = pd.DataFrame([r for r, _ in res])
    df.to_csv(f"{a.out}/episodes.csv", index=False)
    with open(f"{a.out}/details.jsonl", "w") as f:
        for _, d in res:
            f.write(json.dumps(d, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")
    meta = {"args": vars(a), "policy_checksum": policy_checksum(), "n_episodes": len(df),
            "wall_s": round(time.time() - t0, 1), "methods_config": yaml.safe_load(open(a.methods_config)),
            "overrides": a.override, "env_overrides": a.env_override}
    json.dump(meta, open(f"{a.out}/meta.json", "w"), indent=1)
    print(f"{len(df)} episodes in {meta['wall_s']} s -> {a.out}")
    print(df.groupby(["condition", "method"], sort=False).agg(
        success=("success", "mean"), n_probes=("n_probes", "mean"), time=("sim_time", "mean"),
        damage=("damaged", "mean")).round(3).to_string())


if __name__ == "__main__":
    main()
