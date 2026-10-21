"""Calibrate the observation model on a (mass, friction) grid using dedicated seeds.

For every grid point and seed:
  * 'passive': the frozen policy with the outcome monitor, up to its alarm. Records the alarm
    event and the passive feature vector.
  * each probe in PROBE_LIBRARY: a fresh episode, the frozen policy's approach/descent to
    the pre-grasp pose, then the probe. Records the probe feature vector.
Writes results/obs_model/raw.csv and results/obs_model/obs_model.npz.
"""
import os, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
from src.agents import MonitoredFrozenAgent
from src.base_policy import FrozenLiftPolicy, apply_action
from src.conditions import load_experiments, seed_range
from src.environment import FR3LiftEnv
from src.evaluation import env_info
from src.outcome_monitor import MonitorCalibration
from src.probes import PROBE_LIBRARY, FEATURE_NAMES, ProbeSegment, passive_features

EXP = load_experiments()
OM = EXP["obs_model"]
CAL = MonitorCalibration.from_json(open("results/monitor/calibration.json").read())
OUT = "results/obs_model"


def grid():
    ms = np.geomspace(*OM["calib_mass"], OM["n_calib"])
    mus = np.geomspace(*OM["calib_friction"], OM["n_calib"])
    return ms, mus


def run_passive(env, m, mu, seed):
    rng = np.random.default_rng(seed)
    obs = env.reset(m, mu, rng)
    ag = MonitoredFrozenAgent(env_info(env), CAL)
    ag.reset(obs)
    while not ag.done and not ag.monitor.alarm and env.t < 12:
        apply_action(env, ag.act(obs)); env.step(); obs = env.observe()
    f = passive_features(ag.monitor)
    f["alarm"] = bool(ag.monitor.alarm)
    return f


def run_probe(env, m, mu, seed, name):
    rng = np.random.default_rng(seed)
    obs = env.reset(m, mu, rng)
    pol = FrozenLiftPolicy(env.ctrl_dt); pol.reset(obs, env.cfg["block"]["half_size"][2])
    while pol.phase != "grasp":
        apply_action(env, pol.act(obs)); env.step(); obs = env.observe()
    gp = {"x": pol.obj0[0], "y": pol.obj0[1], "z": pol.grasp_z, "yaw": pol.yaw}
    seg = ProbeSegment(PROBE_LIBRARY[name], env.ctrl_dt, gp)
    while not seg.done:
        apply_action(env, seg.act(obs)); env.step(); obs = env.observe()
    f = seg.features()
    f["damaged"] = env.stats["damaged"]
    f["peak_contact_force"] = env.stats["peak_grip_force"]
    return f


def job(args):
    i, j, seed, seg = args
    ms, mus = grid()
    env = FR3LiftEnv()
    f = run_passive(env, ms[i], mus[j], seed) if seg == "passive" else run_probe(env, ms[i], mus[j], seed, seg)
    return {"segment": seg, "i": i, "j": j, "mass": ms[i], "friction": mus[j], "seed": seed, **f}


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--segments", default=",".join(["passive", *["weigh_firm", "weigh_firm_heavyload", "weigh_mid",
                                                               "relift_nominal", "slip_ramp", "squeeze_only"]]))
    ap.add_argument("--out-csv", default=f"{OUT}/raw.csv")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    seeds = list(seed_range(EXP, "obs_model_calibration"))
    n, k = OM["n_calib"], OM["seeds_per_point"]
    assert len(seeds) == n * n * k
    jobs = []
    for seg in args.segments.split(","):
        for idx, s in enumerate(seeds):
            p, r = divmod(idx, k)
            i, j = divmod(p, n)
            jobs.append((i, j, s, seg))
    with Pool(22) as pool:
        rows = pool.map(job, jobs, chunksize=8)
    df = pd.DataFrame(rows)
    df.to_csv(args.out_csv, index=False)
    print(df.groupby("segment")[["reflex"]].mean().round(3).T.to_string())
    if "damaged" in df:
        print("probe damage events:", int(df.damaged.fillna(False).astype(bool).sum()),
              " max contact force:", round(df.peak_contact_force.max(), 1))
