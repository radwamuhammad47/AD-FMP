"""Calibrate the success model of a corrected attempt on dedicated seeds.

Each episode: random (m, mu) (log-uniform over the model grid bounds) and a random correction
(F ~ U[8, 35] N, L ~ U[0.3, 1.8] kg). The frozen policy runs once under CorrectedPolicy.
Fits b0, s0 (hold logistic), a1, b1, s1 (height error | held) by maximum likelihood.
Writes results/success_model/{raw.csv, params.json}.
"""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
from scipy.optimize import minimize
from scipy.special import expit
from src.action_corrector import CorrectedPolicy, Correction
from src.conditions import load_experiments, seed_range
from src.environment import FR3LiftEnv
from src.evaluation import env_info, run_episode

EXP = load_experiments()
OM = EXP["obs_model"]
OUT = "results/success_model"


class OneShot:
    name = "success_calib"

    def __init__(self, info, corr):
        self.info, self.attempt = info, 0
        self.pol = CorrectedPolicy(info["ctrl_dt"], corr)

    def reset(self, obs):
        self.pol.reset(obs, self.info["block_half_height"])

    def act(self, obs):
        return self.pol.act(obs)

    @property
    def done(self):
        return self.pol.done


def job(seed):
    rng = np.random.default_rng([seed, 31])
    m = float(np.exp(rng.uniform(*np.log(OM["calib_mass"]))))
    mu = float(np.exp(rng.uniform(*np.log(OM["calib_friction"]))))
    F, L = float(rng.uniform(8, 35)), float(rng.uniform(0.3, 1.8))
    env = FR3LiftEnv()
    r = run_episode(env, OneShot(env_info(env), Correction(F, L, "calib")), m, mu, seed, keep_trace=True)
    tr = r.pop("trace")
    hold = tr[tr.phase == "hold"]
    held = bool(len(hold) and hold.obj_h.iloc[-1] > 0.10)
    err = float(hold.obj_h.iloc[-50:].mean() - EXP_T) if held else np.nan
    return {"seed": seed, "mass": m, "friction": mu, "F": F, "L": L, "held": held, "signed_err": err,
            "success": r["success"], "failure_mode": r["failure_mode"], "damaged": r["damaged"]}


EXP_T = 0.15

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with Pool(22) as p:
        df = pd.DataFrame(p.map(job, list(seed_range(EXP, "success_model_calibration"))))
    df.to_csv(f"{OUT}/raw.csv", index=False)
    x = np.log(2 * df.friction * df.F / (df.mass * 9.81)).values
    # "clean hold": held and final height within 2 mm of the linear sag model (marginal grasps creep)
    pre = -0.0125 * (df.mass - df.L)
    clean = df.held & ((df.signed_err - pre).abs() < 0.002)
    y = clean.values.astype(float)

    def nll_hold(th):
        p = np.clip(expit((x - th[0]) / np.exp(th[1])), 1e-9, 1 - 1e-9)
        return -(y * np.log(p) + (1 - y) * np.log(1 - p)).sum()
    h = minimize(nll_hold, [0.0, np.log(0.1)], method="Nelder-Mead")
    b0, s0 = float(h.x[0]), float(max(np.exp(h.x[1]), 0.02))   # floor: avoid a degenerate step
    d = df[clean]
    A = np.stack([d.mass - d.L, np.ones(len(d))], 1)
    coef, *_ = np.linalg.lstsq(A, d.signed_err.values, rcond=None)
    s1 = float(np.std(d.signed_err.values - A @ coef))
    cfg_tol = 0.005
    params = {"b0": b0, "s0": s0, "a1": float(coef[0]), "b1": float(coef[1]), "s1": max(s1, 0.0005),
              "tol": cfg_tol, "reflex_margin": 18.0, "damage_force": 40.0, "n": len(df)}
    json.dump(params, open(f"{OUT}/params.json", "w"), indent=1)
    print(json.dumps(params, indent=1))
    print("failure modes:", df.failure_mode.value_counts().to_dict(), " damage:", int(df.damaged.sum()))
    # model check: predicted vs empirical success in deciles
    from src.action_corrector import SuccessModel
    sm = SuccessModel(params)
    df["p_pred"] = [float(sm.prob(r.mass, r.friction, r.F, r.L)) for r in df.itertuples()]
    df["bin"] = pd.cut(df.p_pred, [0, .1, .3, .5, .7, .9, 1.0], include_lowest=True)
    print(df.groupby("bin", observed=True).agg(pred=("p_pred", "mean"), emp=("success", "mean"), n=("success", "size")).round(3).to_string())
