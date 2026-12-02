"""Turn results/graded.csv into tables and figures comparable with the paper's Table 1.

Accuracy uses run 1 (one answer per question, as in the paper's Table 1).
Reproducibility = share of questions whose two runs got the same grade (paper's definition).

Usage: python code/analyze.py
Outputs: results/summary.md, results/table1_comparison.csv, results/by_group.csv,
         results/fig1_grade1_vs_paper.png, results/fig2_by_revision_group.png
"""
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from common import PAPER, RESULTS, load_questions  # noqa: E402

COLORS = {"paper": "#7A5AA6", "closed_book": "#2E1A47", "guideline": "#F2B705"}


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def kappa(a, b):
    a, b = list(a), list(b)
    cats = sorted(set(a) | set(b))
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def setting_name(r):
    return f"{r.source} ({r.condition})"


def main():
    qs = load_questions()[["qid", "revision_tag", "group", "category"]]
    g = pd.read_csv(RESULTS / "graded.csv").dropna(subset=["grade"])
    g["grade"] = g["grade"].astype(int)
    g = g.merge(qs, on="qid", how="left")
    g["setting"] = g.apply(setting_name, axis=1)

    rows, grp_rows = [], []
    rows.append({"setting": "Paper: ChatGPT free, 2023", "n": PAPER["n"],
                 **{f"grade{k}": PAPER[f"grade{k}"] for k in range(1, 5)},
                 "pct_grade1": 100 * PAPER["grade1"] / PAPER["n"],
                 "ci_low": 100 * wilson(PAPER["grade1"], PAPER["n"])[0],
                 "ci_high": 100 * wilson(PAPER["grade1"], PAPER["n"])[1],
                 "reproducibility_pct": 100 * PAPER["reproducibility"], "outdated_answers": None})
    for setting, d in g.groupby("setting"):
        r1 = d[d.run == 1]
        n = r1.qid.nunique()
        k = int((r1.grade == 1).sum())
        lo, hi = wilson(k, n)
        piv = d.pivot_table(index="qid", columns="run", values="grade", aggfunc="first")
        repro = (piv[1] == piv[2]).mean() * 100 if {1, 2} <= set(piv.columns) else float("nan")
        rows.append({"setting": setting, "n": n,
                     **{f"grade{x}": int((r1.grade == x).sum()) for x in range(1, 5)},
                     "pct_grade1": 100 * k / n, "ci_low": 100 * lo, "ci_high": 100 * hi,
                     "reproducibility_pct": repro,
                     "outdated_answers": int((r1.label == "outdated").sum())})
        for grp, dg in r1.groupby("group"):
            kk, nn = int((dg.grade == 1).sum()), len(dg)
            lo2, hi2 = wilson(kk, nn)
            grp_rows.append({"setting": setting, "group": grp, "n": nn, "grade1": kk,
                             "pct_grade1": 100 * kk / nn, "ci_low": 100 * lo2, "ci_high": 100 * hi2})
        # the clear reversals, listed individually
    t1 = pd.DataFrame(rows)
    bg = pd.DataFrame(grp_rows)
    t1.round(1).to_csv(RESULTS / "table1_comparison.csv", index=False)
    bg.round(1).to_csv(RESULTS / "by_group.csv", index=False)

    # Per-question view for changed / partial items
    ch = g[(g.run == 1) & g.revision_tag.isin(["changed", "partial"])]
    changed_view = ch.pivot_table(index=["qid", "revision_tag"], columns="setting",
                                  values="grade", aggfunc="first")

    # Optional: human audit agreement
    audit_txt = "No hand-checked grades yet (fill human_grade in results/audit_sample.csv)."
    ap = RESULTS / "audit_sample.csv"
    if ap.exists():
        a = pd.read_csv(ap)
        a = a[pd.to_numeric(a.get("human_grade"), errors="coerce").notna()]
        if len(a):
            hg = a.human_grade.astype(int)
            agree = (hg == a.grade.astype(int)).mean() * 100
            audit_txt = (f"Hand-checked {len(a)} answers: exact agreement {agree:.0f}%, "
                         f"Cohen's kappa {kappa(hg, a.grade.astype(int)):.2f}.")

    # Figure 1: % grade 1 vs paper
    fig, ax = plt.subplots(figsize=(7, 3.6))
    labels = t1.setting.tolist()
    cols = [COLORS["paper"] if s.startswith("Paper") else
            COLORS["guideline"] if "(guideline)" in s else COLORS["closed_book"] for s in labels]
    y = t1.pct_grade1.values
    err = [y - t1.ci_low.values, t1.ci_high.values - y]
    ax.barh(range(len(labels)), y, xerr=err, color=cols, capsize=3)
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 105)
    ax.set_xlabel("% of 40 ESHRE questions fully correct (grade 1), 95% CI")
    for i, v in enumerate(y):
        ax.text(v + 1.5, i, f"{v:.1f}%", va="center", fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(RESULTS / "fig1_grade1_vs_paper.png", dpi=200)

    # Figure 2: by revision group
    if len(bg):
        fig, ax = plt.subplots(figsize=(7, 3.6))
        settings = bg.setting.unique().tolist()
        w = 0.38
        for j, grp in enumerate(["stable", "post-2014"]):
            d = bg[bg.group == grp].set_index("setting").reindex(settings)
            xs = [i + (j - 0.5) * w for i in range(len(settings))]
            ax.bar(xs, d.pct_grade1, w, yerr=[d.pct_grade1 - d.ci_low, d.ci_high - d.pct_grade1],
                   capsize=3, color="#B9A6D6" if grp == "stable" else "#2E1A47",
                   label=f"{grp} ({int(d.n.iloc[0]) if len(d) else 0} Qs)")
        ax.set_xticks(range(len(settings)), settings, fontsize=8)
        ax.set_ylim(0, 105)
        ax.set_ylabel("% grade 1 (95% CI)")
        ax.legend(frameon=False, fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout()
        fig.savefig(RESULTS / "fig2_by_revision_group.png", dpi=200)

    with open(RESULTS / "summary.md", "w") as f:
        f.write("# Results summary\n\n## Table 1 comparison (ESHRE questions, run 1)\n\n")
        f.write(t1.round(1).to_markdown(index=False))
        f.write("\n\n## By revision group (run 1)\n\nstable = unchanged since 2014; "
                "post-2014 = changed, partially changed, or new in 2022.\n\n")
        f.write(bg.round(1).to_markdown(index=False) if len(bg) else "n/a")
        f.write("\n\n## Changed / partially changed questions (grade, run 1)\n\n")
        f.write(changed_view.to_markdown() if len(changed_view) else "n/a")
        f.write(f"\n\n## Grader check\n\n{audit_txt}\n")
    print(open(RESULTS / "summary.md").read())


if __name__ == "__main__":
    main()
