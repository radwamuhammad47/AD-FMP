"""Outcome monitor: compares predicted and observed outcomes of the frozen policy's lift.

Prediction model (rigid grasp, nominal object, configured load correct):
  * the object moves with the fingers:        pred Δobj_z   = ΔTCP_z
  * the configured load cancels the payload:   pred f_ext_z  = 0 once lifted,
                                               = -m_cfg*g while the object rests on the table
  * the TCP tracks the commanded target:       pred target_z - TCP_z = nominal lag profile

Residual statistics (mean and std per time bin since lift start) are calibrated on nominal
episodes only (``calibrate``). The score at time t is the maximum absolute z-score over the
enabled features. An alarm fires after ``persistence`` consecutive control steps above
``threshold``. No hidden labels or future observations are used.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

import numpy as np

G = 9.81
FEATURES = ("slip", "force", "track")


@dataclass
class MonitorCalibration:
    bin_dt: float
    n_bins: int
    mean: dict
    std: dict
    threshold: float
    persistence: int
    features: tuple = FEATURES

    def to_json(self) -> str:
        return json.dumps({"bin_dt": self.bin_dt, "n_bins": self.n_bins, "mean": self.mean, "std": self.std,
                           "threshold": self.threshold, "persistence": self.persistence,
                           "features": list(self.features)}, indent=1)

    @staticmethod
    def from_json(s: str) -> "MonitorCalibration":
        d = json.loads(s)
        d["features"] = tuple(d["features"])
        return MonitorCalibration(**d)


def residuals(obs: dict, ref: dict) -> dict:
    """Raw residuals of the observation relative to the rigid-grasp nominal prediction.
    ``ref`` holds the TCP/object pose at lift start and the configured load."""
    d_tcp = obs["ee_pos"][2] - ref["tcp_z0"]
    d_obj = obs["obj_pos"][2] - ref["obj_z0"]
    lifted = d_obj > 0.002
    f_pred = 0.0 if lifted else -ref["load_cfg"] * G
    return {"slip": d_tcp - d_obj,
            "force": obs["f_ext"][2] - f_pred,
            "track": obs["ee_target"][2] - obs["ee_pos"][2],
            "dobj": d_obj}                      # logged only; not a monitored feature


@dataclass
class OutcomeMonitor:
    cal: MonitorCalibration | None = None
    features: tuple = FEATURES
    ref: dict | None = None
    k: int = 0
    over: int = 0
    alarm: bool = False
    alarm_t: float | None = None
    history: list = field(default_factory=list)

    def start(self, obs: dict, load_cfg: float):
        """Call at the first control step of the lift phase."""
        self.ref = {"tcp_z0": float(obs["ee_pos"][2]), "obj_z0": float(obs["obj_pos"][2]), "load_cfg": load_cfg,
                    "t0": float(obs["t"])}
        self.k, self.over, self.alarm, self.alarm_t = 0, 0, False, None
        self.history = []

    def update(self, obs: dict) -> bool:
        if self.ref is None:
            return False
        r = residuals(obs, self.ref)
        z = {}
        if self.cal is not None:
            b = min(int((obs["t"] - self.ref["t0"]) / self.cal.bin_dt), self.cal.n_bins - 1)
            for f in self.features:
                z[f] = (r[f] - self.cal.mean[f][b]) / self.cal.std[f][b]
            score = max(abs(v) for v in z.values())
            self.over = self.over + 1 if score > self.cal.threshold else 0
            if not self.alarm and self.over >= self.cal.persistence:
                self.alarm, self.alarm_t = True, float(obs["t"])
        else:
            score = float("nan")
        self.history.append({"t": float(obs["t"]), **{f"r_{k}": v for k, v in r.items()},
                             **{f"z_{k}": v for k, v in z.items()}, "score": score})
        self.k += 1
        return self.alarm


def calibrate(residual_runs: list[list[dict]], bin_dt: float, duration: float, persistence: int,
              target_far: float, std_floor: dict, features: tuple = FEATURES) -> tuple[MonitorCalibration, dict]:
    """Fit per-bin mean/std from nominal residual histories, then choose the smallest threshold
    whose episode-level false-alarm rate on these runs is <= target_far.
    Returns (calibration, diagnostics)."""
    n_bins = int(np.ceil(duration / bin_dt))
    mean, std = {}, {}
    for f in features:
        bins = [[] for _ in range(n_bins)]
        for run in residual_runs:
            for row in run:
                b = min(int(row["dt"] / bin_dt), n_bins - 1)
                bins[b].append(row[f"r_{f}"])
        mean[f] = [float(np.mean(x)) if x else 0.0 for x in bins]
        std[f] = [float(max(np.std(x), std_floor[f])) if x else std_floor[f] for x in bins]

    def episode_max_persistent(run, cal_mean, cal_std):
        # largest threshold that would have been exceeded for `persistence` consecutive steps
        zs = []
        for row in run:
            b = min(int(row["dt"] / bin_dt), n_bins - 1)
            zs.append(max(abs((row[f"r_{f}"] - cal_mean[f][b]) / cal_std[f][b]) for f in features))
        zs = np.array(zs)
        if len(zs) < persistence:
            return 0.0
        win = np.lib.stride_tricks.sliding_window_view(zs, persistence).min(axis=1)
        return float(win.max())

    peaks = np.array([episode_max_persistent(r, mean, std) for r in residual_runs])
    thr = float(np.quantile(peaks, 1 - target_far)) * 1.05 if len(peaks) else 5.0
    cal = MonitorCalibration(bin_dt, n_bins, mean, std, thr, persistence, features)
    return cal, {"episode_peak_scores": peaks.tolist(), "threshold": thr}
