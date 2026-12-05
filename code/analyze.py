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

COLORS = {"paper": "#7A5AA6", "closed_book": "#2E1A47", "guideline": "#F2B705", "web": "#C2410C"}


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


def load_graded():
    qs = load_questions()[["qid", "revision_tag", "group", "category"]]
    g = pd.read_csv(RESULTS / "graded.csv").dropna(subset=["grade"])
    g["grade"] = g["grade"].astype(int)
    keys = ["source", "condition", "qid", "run"]
    ex = RESULTS / "exclusions.csv"
    n_ex = 0
    if ex.exists():
        e = pd.read_csv(ex)[keys]
        m = g.merge(e, on=keys, how="left", indicator=True)
        n_ex = int((m["_merge"] == "both").sum())
        g = m[m["_merge"] == "left_only"].drop(columns="_merge")
    g = g.merge(qs, on="qid", how="left")
    g["setting"] = g.apply(setting_name, axis=1)
    return g, n_ex


def apply_human(g):
    """Return (corrected grades, review dataframe with human grades, agreement text)."""
    hp = RESULTS / "human_review.csv"
    keys = ["source", "condition", "qid", "run"]
    if not hp.exists():
        return g, None, "No human review file."
    h = pd.read_csv(hp, encoding="utf-8-sig")
    h["human_grade"] = pd.to_numeric(h["human_grade"], errors="coerce")
    h = h.dropna(subset=["human_grade"])
    if not len(h):
        return g, None, "Human review not filled in yet (results/human_review.csv)."
    h["human_grade"] = h["human_grade"].astype(int)
    h["human_label"] = h["human_label"].fillna("").astype(str).str.strip()
    c = g.merge(h[keys + ["human_grade", "human_label"]], on=keys, how="left")
    has = c["human_grade"].notna()
    c.loc[has, "grade"] = c.loc[has, "human_grade"].astype(int)
    lab = has & (c["human_label"].fillna("") != "")
    c.loc[lab, "label"] = c.loc[lab, "human_label"]
    c["grade"] = c["grade"].astype(int)
    agree = (h["human_grade"] == h["llm_grade"]).mean() * 100
    txt = (f"Hand-reviewed {len(h)} answers (all run-1 answers to the 8 changed/partially changed "
           f"questions). Exact grade agreement with the LLM grader: {agree:.0f}%, Cohen's kappa "
           f"{kappa(h.human_grade, h.llm_grade):.2f}. Human grades replace LLM grades in the corrected tables.")
    return c, h, txt


def tables(g, repro_g=None):
    """Accuracy from g (run 1). Reproducibility from repro_g (default g): both runs must share one grader."""
    repro_g = g if repro_g is None else repro_g
    rows, grp_rows = [], []
    rows.append({"setting": "Paper: ChatGPT free, 2023", "n": PAPER["n"],
                 **{f"grade{k}": PAPER[f"grade{k}"] for k in range(1, 5)},
                 "pct_grade1": 100 * PAPER["grade1"] / PAPER["n"],
                 "ci_low": 100 * wilson(PAPER["grade1"], PAPER["n"])[0],
                 "ci_high": 100 * wilson(PAPER["grade1"], PAPER["n"])[1],
                 "reproducibility_pct": 100 * PAPER["reproducibility"], "repro_n": 40,
                 "outdated_answers": None})
    for setting, d in g.groupby("setting"):
        r1 = d[d.run == 1]
        n = r1.qid.nunique()
        k = int((r1.grade == 1).sum())
        lo, hi = wilson(k, n)
        piv = repro_g[repro_g.setting == setting].pivot_table(index="qid", columns="run", values="grade", aggfunc="first")
        if {1, 2} <= set(piv.columns):
            both = piv.dropna(subset=[1, 2])
            repro, rn = (both[1] == both[2]).mean() * 100, len(both)
        else:
            repro, rn = float("nan"), 0
        rows.append({"setting": setting, "n": n,
                     **{f"grade{x}": int((r1.grade == x).sum()) for x in range(1, 5)},
                     "pct_grade1": 100 * k / n, "ci_low": 100 * lo, "ci_high": 100 * hi,
                     "reproducibility_pct": repro, "repro_n": rn,
                     "outdated_answers": int((r1.label == "outdated").sum())})
        for grp, dg in r1.groupby("group"):
            kk, nn = int((dg.grade == 1).sum()), len(dg)
            lo2, hi2 = wilson(kk, nn)
            grp_rows.append({"setting": setting, "group": grp, "n": nn, "grade1": kk,
                             "pct_grade1": 100 * kk / nn, "ci_low": 100 * lo2, "ci_high": 100 * hi2})
    return pd.DataFrame(rows), pd.DataFrame(grp_rows)


PRETTY = {"Paper: ChatGPT free, 2023": "Paper: ChatGPT free (2023)",
          "chatgpt_free (default_web_search)": "ChatGPT free, web search (2026)",
          "gemini (closed_book)": "Gemini 3.5 Flash, closed-book",
          "gemini (guideline)": "Gemini 3.5 Flash + guideline text"}


def figures(t1, bg, suffix_note):
    fig, ax = plt.subplots(figsize=(7, 3.6))
    labels = t1.setting.tolist()
    cols = [COLORS["paper"] if s.startswith("Paper") else
            COLORS["guideline"] if "(guideline)" in s else COLORS["web"] if "web_search" in s
            else COLORS["closed_book"] for s in labels]
    y = t1.pct_grade1.values
    err = [(y - t1.ci_low.values).clip(min=0), (t1.ci_high.values - y).clip(min=0)]
    ax.barh(range(len(labels)), y, xerr=err, color=cols, capsize=3)
    ax.set_yticks(range(len(labels)), [PRETTY.get(x, x) for x in labels])
    ax.invert_yaxis()
    ax.set_xlim(0, 115)
    ax.set_xlabel("% of the 40 ESHRE questions fully correct (grade 1), 95% CI")
    for i, (v, hi) in enumerate(zip(y, t1.ci_high.values)):
        ax.text(hi + 1.5, i, f"{v:.1f}%", va="center", fontsize=9, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(RESULTS / "fig1_grade1_vs_paper.png", dpi=200)
    plt.close(fig)
    if len(bg):
        fig, ax = plt.subplots(figsize=(7, 3.6))
        settings = bg.setting.unique().tolist()
        w = 0.38
        for j, grp in enumerate(["stable", "post-2014"]):
            d = bg[bg.group == grp].set_index("setting").reindex(settings)
            xs = [i + (j - 0.5) * w for i in range(len(settings))]
            ax.bar(xs, d.pct_grade1, w,
                   yerr=[(d.pct_grade1 - d.ci_low).clip(lower=0), (d.ci_high - d.pct_grade1).clip(lower=0)],
                   capsize=3, color="#B9A6D6" if grp == "stable" else "#2E1A47",
                   label=("unchanged since 2014" if grp == "stable" else "changed, partial or new in 2022") + f" ({int(d.n.iloc[0]) if len(d) else 0} Qs)")
        ax.set_xticks(range(len(settings)), [PRETTY.get(x, x).replace(", ", ",\n") for x in settings], fontsize=8)
        ax.set_ylim(0, 105)
        ax.set_ylabel("% fully correct (grade 1), 95% CI")
        ax.legend(frameon=False, fontsize=8, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout()
        fig.savefig(RESULTS / "fig2_by_revision_group.png", dpi=200)
        plt.close(fig)


def main():
    g, n_ex = load_graded()
    t_llm, bg_llm = tables(g)
    gc, h, human_txt = apply_human(g)
    t_cor, bg_cor = tables(gc, repro_g=g)
    final_t, final_bg = (t_cor, bg_cor) if h is not None else (t_llm, bg_llm)
    final_t.round(1).to_csv(RESULTS / "table1_comparison.csv", index=False)
    final_bg.round(1).to_csv(RESULTS / "by_group.csv", index=False)
    t_llm.round(1).to_csv(RESULTS / "table1_llm_grader_only.csv", index=False)
    figures(final_t, final_bg, " (human-corrected)" if h is not None else "")

    src = gc if h is not None else g
    ch = src[(src.run == 1) & src.revision_tag.isin(["changed", "partial"])]
    changed_view = ch.pivot_table(index=["qid", "revision_tag"], columns="setting",
                                  values="grade", aggfunc="first")
    with open(RESULTS / "summary.md", "w") as f:
        f.write("# Results summary\n\n")
        f.write(f"Excluded rows (see results/exclusions.csv): {n_ex}\n\n")
        f.write("## Grader check\n\n" + human_txt + "\n\n")
        f.write("## Table 1 comparison (ESHRE questions, run 1)" +
                (" -- human-corrected\n\n" if h is not None else "\n\n"))
        f.write(final_t.round(1).to_markdown(index=False))
        if h is not None:
            f.write("\n\n## Same table, LLM grader only (before human review)\n\n")
            f.write(t_llm.round(1).to_markdown(index=False))
        f.write("\n\n## By revision group (run 1)\n\nstable = unchanged since 2014; "
                "post-2014 = changed, partially changed, or new in 2022.\n\n")
        f.write(final_bg.round(1).to_markdown(index=False) if len(final_bg) else "n/a")
        f.write("\n\n## Changed / partially changed questions (grade, run 1)\n\n")
        f.write(changed_view.to_markdown() if len(changed_view) else "n/a")
        if h is not None:
            f.write("\n\n## Human-reviewed answers labelled outdated\n\n")
            od = h[h.human_label.str.lower() == "outdated"][["source", "condition", "qid", "run", "human_grade"]]
            f.write(od.to_markdown(index=False) if len(od) else "none")
        f.write("\n")
    print(open(RESULTS / "summary.md").read())


if __name__ == "__main__":
    main()
