"""Summaries, paired tests and plots for an experiment directory.

usage: analyze_results.py results/test/main_robust [--ref E_active]
Writes <dir>/summary.csv, <dir>/paired_tests.csv, <dir>/diagnosis_quality.csv, <dir>/report.md, <dir>/plots/*.png
All failed trials are included; nothing is filtered.
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
from scipy.stats import binomtest
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.evaluation import wilson_ci

HYPS = ["H1", "H2", "H3", "H4"]
ORDER = ["A_frozen", "B_fixed", "C_random", "D_passive", "E_active", "E_fixedprobe", "F_oracle", "G_sysid"]


def summarize(df):
    rows = []
    for (c, m), g in df.groupby(["condition", "method"], sort=False):
        k, n = int(g.success.sum()), len(g)
        lo, hi = wilson_ci(k, n)
        row = {"condition": c, "method": m, "n": n, "success": k / n, "ci_lo": lo, "ci_hi": hi,
               "time_mean": g.sim_time.mean(), "probes_mean": g.n_probes.mean() if "n_probes" in g else np.nan,
               "alarm_rate": g.alarm.mean() if "alarm" in g else np.nan,
               "peak_contact_force_max": g.peak_contact_force.max(),
               "damage_rate": g.damaged.mean(), "abort_rate": g.aborted.mean() if "aborted" in g else 0.0}
        if "harmful" in g:
            row["harmful_rate"] = g.harmful.mean()
            row["drop_from_height_rate"] = g.drop_from_height.mean()
            row["reflex_rate"] = (g.reflex_events > 0).mean()
        for mode in ["success", "drop", "height", "reflex", "damage", "timeout"]:
            row[f"fm_{mode}"] = (g.failure_mode == mode).mean()
        if c.endswith("H4_nominal"):
            interv = (g.n_probes.fillna(0) > 0) | (~g.corr_label.isin([np.nan, None, "H4", "none"]) & g.corr_label.notna()) \
                if "corr_label" in g else pd.Series(False, index=g.index)
            row["unnecessary_intervention_rate"] = float(interv.mean())
        rows.append(row)
    return pd.DataFrame(rows)


def paired_tests(df, ref):
    rows = []
    for c, g in df.groupby("condition", sort=False):
        a = g[g.method == ref].set_index("seed").success
        for m in g.method.unique():
            if m == ref:
                continue
            b = g[g.method == m].set_index("seed").success
            s = a.index.intersection(b.index)
            x, y = a[s].astype(bool), b[s].astype(bool)
            n10, n01 = int((x & ~y).sum()), int((~x & y).sum())
            p = binomtest(n10, n10 + n01, 0.5).pvalue if n10 + n01 else 1.0
            d = x.mean() - y.mean()
            rng = np.random.default_rng(0)
            idx = rng.integers(0, len(s), (2000, len(s)))
            bs = x.values[idx].mean(1) - y.values[idx].mean(1)
            rows.append({"condition": c, "ref": ref, "other": m, "n_pairs": len(s), "diff": d,
                         "diff_ci_lo": np.quantile(bs, 0.025), "diff_ci_hi": np.quantile(bs, 0.975),
                         "ref_only_success": n10, "other_only_success": n01, "mcnemar_exact_p": p})
    return pd.DataFrame(rows)


def diagnosis_quality(df):
    rows = []
    d = df[df.map_hyp.notna()] if "map_hyp" in df else df.iloc[:0]
    for (c, m), g in d.groupby(["condition", "method"], sort=False):
        P = g[[f"p_{h}" for h in HYPS]].values
        Y = np.stack([(g.region == h).values for h in HYPS], 1).astype(float)
        conf = P.max(1)
        correct = (g.map_hyp == g.region).values
        bins = np.linspace(0, 1, 11)
        ece = 0.0
        for lo, hi in zip(bins[:-1], bins[1:]):
            sel = (conf > lo) & (conf <= hi)
            if sel.any():
                ece += sel.mean() * abs(conf[sel].mean() - correct[sel].mean())
        rows.append({"condition": c, "method": m, "n_diagnosed": len(g), "accuracy": correct.mean(),
                     "brier": ((P - Y) ** 2).sum(1).mean(), "ece": ece,
                     "mean_p_true": float((P * Y).sum(1).mean()), "mean_confidence": conf.mean(),
                     "mass_abs_err": float(np.abs(g.mass_mean - g.mass).mean()),
                     "fric_abs_err": float(np.abs(g.fric_mean - g.friction).mean())})
    return pd.DataFrame(rows)


def plots(df, summ, out):
    os.makedirs(f"{out}/plots", exist_ok=True)
    conds = list(dict.fromkeys(summ.condition))
    meths = [m for m in ORDER if m in set(summ.method)] + [m for m in summ.method.unique() if m not in ORDER]
    fig, ax = plt.subplots(figsize=(max(10, 1.6 * len(conds)), 4.5))
    w = 0.8 / len(meths)
    cmap = plt.get_cmap("tab10")
    for i, m in enumerate(meths):
        s = summ[summ.method == m].set_index("condition").reindex(conds)
        x = np.arange(len(conds)) + (i - len(meths) / 2 + 0.5) * w
        ax.bar(x, s.success, w, color=cmap(i % 10), label=m)
        ax.errorbar(x, s.success, yerr=[s.success - s.ci_lo, s.ci_hi - s.success], fmt="none", ecolor="k", lw=0.8)
    ax.set_xticks(np.arange(len(conds)), [c.replace(":", "\n") for c in conds], fontsize=8)
    ax.set_ylabel("task success (95% Wilson CI)"); ax.set_ylim(0, 1.05)
    ax.legend(fontsize=7, ncol=4, loc="lower right"); ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); fig.savefig(f"{out}/plots/success_by_condition.png", dpi=140); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4.5))
    agg = summ[~summ.condition.str.endswith("H4_nominal")].groupby("method").agg(success=("success", "mean"),
                                                                                time=("time_mean", "mean"))
    for i, (m, r) in enumerate(agg.reindex([x for x in meths if x in agg.index]).iterrows()):
        ax.scatter(r.time, r.success, color=cmap(meths.index(m) % 10), s=50)
        ax.annotate(m, (r.time, r.success), fontsize=7, xytext=(4, 2), textcoords="offset points")
    ax.set_xlabel("mean episode time (s)"); ax.set_ylabel("mean success over changed conditions")
    ax.grid(alpha=0.3); fig.tight_layout(); fig.savefig(f"{out}/plots/success_vs_time.png", dpi=140); plt.close(fig)

    if "map_hyp" in df:
        d = df[df.map_hyp.notna()]
        fig, ax = plt.subplots(figsize=(5, 5))
        for i, m in enumerate([x for x in meths if x in set(d.method)]):
            g = d[d.method == m]
            conf = g[[f"p_{h}" for h in HYPS]].max(axis=1).values
            corr = (g.map_hyp == g.region).values
            bins = np.linspace(0, 1, 11); xs, ys = [], []
            for lo, hi in zip(bins[:-1], bins[1:]):
                sel = (conf > lo) & (conf <= hi)
                if sel.sum() >= 5:
                    xs.append(conf[sel].mean()); ys.append(corr[sel].mean())
            ax.plot(xs, ys, "o-", label=m, color=cmap(meths.index(m) % 10))
        ax.plot([0, 1], [0, 1], "k--", lw=0.8); ax.set_xlabel("MAP hypothesis probability"); ax.set_ylabel("empirical accuracy")
        ax.legend(fontsize=7); ax.grid(alpha=0.3); fig.tight_layout(); fig.savefig(f"{out}/plots/reliability.png", dpi=140); plt.close(fig)

    if "probes" in df:
        d = df[df.method.isin(["E_active", "C_random"]) & df.probes.notna()]
        if len(d):
            ex = d.assign(probe=d.probes.str.split("|")).explode("probe").reset_index(drop=True)
            tab = pd.crosstab([ex.method, ex.condition], ex.probe)
            tab.to_csv(f"{out}/probe_usage.csv")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--ref", default="E_active")
    a = ap.parse_args()
    df = pd.read_csv(f"{a.dir}/episodes.csv")
    summ = summarize(df); summ.to_csv(f"{a.dir}/summary.csv", index=False)
    pt = paired_tests(df, a.ref) if a.ref in set(df.method) else pd.DataFrame()
    pt.to_csv(f"{a.dir}/paired_tests.csv", index=False)
    dq = diagnosis_quality(df); dq.to_csv(f"{a.dir}/diagnosis_quality.csv", index=False)
    plots(df, summ, a.dir)
    piv = summ.pivot(index="condition", columns="method", values="success")
    piv = piv[[m for m in ORDER if m in piv.columns] + [m for m in piv.columns if m not in ORDER]]
    lines = [f"# Results: {a.dir}", "", f"Episodes: {len(df)}; policy checksum(s): {sorted(df.policy_checksum.unique())}", "",
             "## Success rate (95% Wilson CI in summary.csv)", "", piv.round(3).to_markdown(), ""]
    if len(pt):
        lines += [f"## Paired comparisons vs {a.ref} (same seeds; exact McNemar)", "",
                  pt.round(4).to_markdown(index=False), ""]
    if len(dq):
        lines += ["## Diagnosis quality", "", dq.round(3).to_markdown(index=False), ""]
    cols = [c for c in ["condition", "method", "time_mean", "probes_mean", "harmful_rate", "drop_from_height_rate",
                        "reflex_rate", "damage_rate", "abort_rate", "peak_contact_force_max",
                        "unnecessary_intervention_rate"] if c in summ]
    lines += ["## Cost, safety and interventions", "", summ[cols].round(3).to_markdown(index=False), ""]
    open(f"{a.dir}/report.md", "w").write("\n".join(lines))
    print("\n".join(lines[:12 + len(piv)]))


if __name__ == "__main__":
    main()
