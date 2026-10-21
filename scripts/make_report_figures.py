"""Figures for docs/technical_report.md (static PNG, light surface).
Method colours are fixed across all figures (reference categorical palette, fixed slot order)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.evaluation import wilson_ci

OUT = "docs/figures"; os.makedirs(OUT, exist_ok=True)
SURF, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
COL = {"E_active": "#2a78d6", "E_fixedprobe": "#eb6834", "D_passive": "#1baf7a", "G_sysid": "#eda100",
       "B_fixed": "#e87ba4", "C_random": "#008300", "F_oracle": "#4a3aa7", "A_frozen": "#8b8a85"}
LBL = {"E_active": "Active diagnosis (E)", "E_fixedprobe": "Fixed probe (E-fixed)", "D_passive": "Passive diagnosis (D)",
       "G_sysid": "Payload sysID (G)", "B_fixed": "Fixed correction (B)", "C_random": "Random probes (C)",
       "F_oracle": "Oracle (F)", "A_frozen": "Frozen only (A)"}
plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "figure.facecolor": SURF, "axes.facecolor": SURF, "text.color": INK})


def style(ax):
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)


def grouped(ax, df, conds, methods, value="success", ylabel="task success", ci=True):
    w = 0.8 / len(methods)
    for i, m in enumerate(methods):
        xs, ys, lo, hi = [], [], [], []
        for j, c in enumerate(conds):
            g = df[(df.condition == c) & (df.method == m)]
            if not len(g):
                continue
            v = g[value].astype(float)
            p = v.mean(); xs.append(j + (i - len(methods) / 2 + 0.5) * w); ys.append(p)
            if ci:
                a, b = wilson_ci(int(v.sum()), len(v)); lo.append(max(p - a, 0)); hi.append(max(b - p, 0))
        ax.bar(xs, ys, w * 0.92, color=COL[m], label=LBL[m], edgecolor=SURF, linewidth=1)
        if ci:
            ax.errorbar(xs, ys, yerr=[lo, hi], fmt="none", ecolor=INK2, lw=0.8, capsize=1.5)
    ax.set_xticks(range(len(conds)), [c.split(":")[0] + "\n" + c.split(":")[1].replace("_", " ") for c in conds])
    ax.set_ylabel(ylabel); style(ax)


# Fig 1: main robust test (v1, pre-registered)
d1 = pd.read_csv("results/test/main_robust/episodes.csv")
conds = ["dev:H1_heavy", "dev:H2_slippery", "dev:H3_both", "unseen:H1_heavy", "unseen:H2_slippery", "unseen:mild"]
meths = ["E_active", "E_fixedprobe", "D_passive", "G_sysid", "B_fixed"]   # documented validated slot order 1-5
fig, ax = plt.subplots(figsize=(9, 3.4))
grouped(ax, d1, conds, meths); ax.set_ylim(0, 1.08)
ax.legend(ncol=5, fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.18))
ax.set_title("Robust objects, pre-registered test v1 (n = 200 per bar, 95% Wilson CI)", fontsize=10, pad=24, loc="left")
fig.tight_layout(); fig.savefig(f"{OUT}/fig1_main_v1.png", dpi=160); plt.close(fig)

# Fig 2: the unseen-heavy failure and its resolution across versions
rows = []
for ver, path, cond in [("v1\nEIG", "results/test/main_robust", "unseen:H1_heavy"),
                        ("v2\nEIG + robust stop", "results/test/main_robust_v2", "unseen:H1_heavy"),
                        ("v3\nVOI (old unseen)", "results/test/main_robust_v3", "unseen:H1_heavy"),
                        ("v3\nVOI (unseen2)", "results/test/main_robust_v3", "unseen2:H1_heavy")]:
    d = pd.read_csv(f"{path}/episodes.csv")
    for m in ["E_active", "E_fixedprobe"]:
        g = d[(d.condition == cond) & (d.method == m)].success
        a, b = wilson_ci(int(g.sum()), len(g)); rows.append((ver, m, g.mean(), a, b, len(g)))
r = pd.DataFrame(rows, columns=["ver", "method", "p", "lo", "hi", "n"])
fig, ax = plt.subplots(figsize=(6.4, 3.0))
vers = list(dict.fromkeys(r.ver))
for i, m in enumerate(["E_active", "E_fixedprobe"]):
    s = r[r.method == m]; x = np.arange(len(vers)) + (i - 0.5) * 0.36
    ax.bar(x, s.p, 0.33, color=COL[m], label=LBL[m], edgecolor=SURF)
    ax.errorbar(x, s.p, yerr=[np.clip(s.p - s.lo, 0, None), np.clip(s.hi - s.p, 0, None)], fmt="none", ecolor=INK2, lw=0.8, capsize=1.5)
    for xx, pp, hh in zip(x, s.p, s.hi):
        ax.text(xx, hh + 0.025, f"{pp:.2f}", ha="center", fontsize=7.5, color=INK)
ax.set_xticks(range(len(vers)), vers); ax.set_ylim(0, 1.15); ax.set_ylabel("success, unseen heavy objects")
style(ax); ax.legend(frameon=False, fontsize=8, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.22))
ax.set_title("Unseen heavy objects: active vs fixed probe across method versions", fontsize=10, loc="left")
fig.set_size_inches(6.4, 3.5); fig.tight_layout(); fig.savefig(f"{OUT}/fig2_unseen_heavy_versions.png", dpi=160); plt.close(fig)

# Fig 3: fragile scenario, infeasible H3: harmful vs safe stop
f = pd.read_csv("results/test/fragile/episodes.csv"); f = f[f.condition == "dev:H3_both"]
ms = ["B_fixed", "G_sysid", "D_passive", "C_random", "E_active", "E_fixedprobe", "F_oracle"]
fig, ax = plt.subplots(figsize=(6.6, 3.0))
harm = [f[f.method == m].harmful.mean() for m in ms]
abort = [f[f.method == m].aborted.astype(float).mean() for m in ms]
x = np.arange(len(ms))
ax.bar(x - 0.18, harm, 0.34, color=[COL[m] for m in ms], edgecolor=SURF, label="harmful (reflex/damage/drop)")
ax.bar(x + 0.18, abort, 0.34, color=[COL[m] for m in ms], edgecolor=INK2, hatch="////", alpha=0.45, label="safe stop")
for xx, h, a_ in zip(x, harm, abort):
    ax.text(xx - 0.18, h + 0.02, f"{h:.2f}", ha="center", fontsize=7.5); ax.text(xx + 0.18, a_ + 0.02, f"{a_:.2f}", ha="center", fontsize=7.5)
ax.set_xticks(x, [LBL[m].replace(" (", "\n(").replace(" ", "\n", 1) if len(LBL[m]) > 14 else LBL[m] for m in ms], fontsize=7.5)
ax.set_ylim(0, 1.15); style(ax)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(facecolor=INK2, label="harmful (reflex / damage / drop)"),
                   Patch(facecolor="#d9d8d3", edgecolor=INK2, hatch="////", label="safe stop (abort)")],
          frameon=False, fontsize=8, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.32))
ax.set_title("Fragile objects, infeasible case (needs > 18 N): harm vs safe stop, n = 100", fontsize=10, loc="left")
fig.set_size_inches(6.8, 3.9); fig.tight_layout(); fig.savefig(f"{OUT}/fig3_fragile_infeasible.png", dpi=160); plt.close(fig)

# Fig 4: probes per episode where probing is (not) needed: adaptivity of VOI-active vs fixed probe
a = pd.read_csv("results/ablations/all_episodes.csv")
nz = pd.read_csv("results/ablations/noisy/episodes.csv"); nz["variant"] = "noisy:" + nz.method
a = pd.concat([a[a.ablation != "noisy"], nz])
cases = [("standard", "dev:H2_slippery", ""), ("standard", "dev:H1_heavy", ""),
         ("loose tolerance", "dev:H2_slippery", "loose:"), ("loose tolerance", "dev:H1_heavy", "loose:"),
         ("3x noise, nominal\n(false alarms)", "dev:H4_nominal", "noisy:")]
fig, ax = plt.subplots(figsize=(6.6, 3.0))
for i, m in enumerate(["E_active", "E_fixedprobe"]):
    vals = [a[(a.variant == pre + m) & (a.condition == c)].n_probes.mean() for _, c, pre in cases]
    x = np.arange(len(cases)) + (i - 0.5) * 0.36
    ax.bar(x, vals, 0.33, color=COL[m], label=LBL[m], edgecolor=SURF)
    for xx, v in zip(x, vals):
        ax.text(xx, v + 0.03, f"{v:.2f}", ha="center", fontsize=7.5)
ax.set_xticks(range(len(cases)), [f"{s}\n{c.split(':')[1].replace('_', ' ')}" for s, c, _ in cases], fontsize=7.5)
ax.set_ylabel("probes per episode"); ax.set_ylim(0, 1.2); style(ax)
ax.legend(frameon=False, fontsize=8, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.3))
ax.set_title("Probing effort (success equal, 0.95-1.00, in every pair shown)", fontsize=10, loc="left")
fig.set_size_inches(6.6, 3.7); fig.tight_layout(); fig.savefig(f"{OUT}/fig4_probe_adaptivity.png", dpi=160); plt.close(fig)
print("figures written to", OUT)
