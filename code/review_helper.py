"""Walk through results/human_review.csv one answer at a time and record your grade.

For each row it shows the question, the ESHRE 2022 answer key, the 2014 position, the chatbot's
answer, and what the LLM grader said. You type:
  grade: 1 = completely correct, 2 = correct but missing key info,
         3 = mix of correct and contradicting info, 4 = wrong / off-topic
  label: c = current, o = outdated (matches 2014 where 2022 differs), e = other_error
Press f to see the full answer, s to skip, q to quit. Progress is saved after every row.

Usage: python code/review_helper.py
"""
import sys
import textwrap

import pandas as pd

from common import RESULTS

CSV = RESULTS / "human_review.csv"
LABELS = {"c": "current", "o": "outdated", "e": "other_error"}

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass


def wrap(t, width=100, indent="   "):
    return "\n".join(textwrap.fill(p, width, initial_indent=indent, subsequent_indent=indent)
                     for p in str(t).splitlines() if p.strip())


def main():
    df = pd.read_csv(CSV, encoding="utf-8-sig", dtype=str).fillna("")
    todo = [i for i in df.index if df.at[i, "human_grade"].strip() == ""]
    print(f"{len(todo)} of {len(df)} rows left to grade.\n")
    for k, i in enumerate(todo, 1):
        r = df.loc[i]
        print("=" * 100)
        print(f"[{k}/{len(todo)}]  Q{r.qid}  ({r.revision_tag})   {r.source} / {r.condition} / run {r.run}")
        print("QUESTION:\n" + wrap(r.question))
        print("ANSWER KEY (ESHRE 2022):\n" + wrap(r.eshre_2022))
        print("2014 POSITION:\n" + wrap(r.eshre_2014))
        if r.reviewer_note:
            print("NOTE:\n" + wrap(r.reviewer_note))
        print("CHATBOT ANSWER (first part):\n" + wrap(r.answer[:1500]) + ("\n   [...]" if len(r.answer) > 1500 else ""))
        print(f"LLM GRADER: {r.llm_grade} / {r.llm_label} - {r.llm_reason}")
        while True:
            g = input("Your grade 1-4 (f=full answer, s=skip, q=quit): ").strip().lower()
            if g == "f":
                print(wrap(r.answer))
                continue
            if g in ("s", "q", "1", "2", "3", "4"):
                break
        if g == "q":
            break
        if g == "s":
            continue
        while True:
            lab = input("Label  c=current  o=outdated  e=other_error: ").strip().lower()
            if lab in LABELS:
                break
        df.at[i, "human_grade"], df.at[i, "human_label"] = g, LABELS[lab]
        df.to_csv(CSV, index=False, encoding="utf-8-sig")
        print("   saved\n")
    left = (df["human_grade"].str.strip() == "").sum()
    print(f"Done for now. {left} rows still ungraded. Next: python code/analyze.py")


if __name__ == "__main__":
    main()
