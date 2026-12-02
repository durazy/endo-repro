"""Ask Gemini the paper's 40 ESHRE questions under two conditions, twice each.

Condition A (closed_book): the question exactly as in the paper's Data S1, nothing else.
                           This mirrors the original study's setup.
Condition C (guideline):   the matching ESHRE 2022 recommendation pasted above the question.

Each (question, condition, run) is an independent API call, so the two runs play the role of
the paper's "ask each question twice in a new chat".

Usage:
    export GEMINI_API_KEY=...
    python code/run_gemini.py --model gemini-2.5-flash
The script resumes: rows already in the output file are skipped.
"""
import argparse
import csv
import datetime as dt
import time

from common import RESULTS, call_gemini, gemini_client, load_questions

PROMPT_C = (
    "Here is the relevant recommendation from the 2022 ESHRE guideline on endometriosis:\n"
    "\"{rec}\"\n\n"
    "{question}"
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gemini-2.5-flash",
                    help="Gemini model name; check https://aistudio.google.com for current names")
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--conditions", default="closed_book,guideline")
    ap.add_argument("--sleep", type=float, default=4.0, help="seconds between calls (free-tier rate limits)")
    ap.add_argument("--out", default=str(RESULTS / "gemini_answers.csv"))
    args = ap.parse_args()

    qs = load_questions()
    conds = args.conditions.split(",")
    RESULTS.mkdir(exist_ok=True)

    done = set()
    try:
        with open(args.out, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                done.add((int(r["qid"]), r["condition"], int(r["run"])))
    except FileNotFoundError:
        with open(args.out, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["source", "model", "condition", "qid", "run", "timestamp", "answer"])

    client = gemini_client()
    total = len(qs) * len(conds) * args.runs
    n = 0
    for run in range(1, args.runs + 1):
        for cond in conds:
            for _, q in qs.iterrows():
                n += 1
                key = (int(q.qid), cond, run)
                if key in done:
                    continue
                prompt = q.question if cond == "closed_book" else PROMPT_C.format(
                    rec=q.eshre_2022_recommendation, question=q.question)
                answer = call_gemini(client, args.model, prompt)
                with open(args.out, "a", newline="", encoding="utf-8") as f:
                    csv.writer(f).writerow(["gemini", args.model, cond, int(q.qid), run,
                                            dt.datetime.now().isoformat(timespec="seconds"), answer])
                print(f"[{n}/{total}] run {run} {cond} Q{int(q.qid)}: {answer[:70]!r}")
                time.sleep(args.sleep)
    print(f"Done -> {args.out}")


if __name__ == "__main__":
    main()
