"""Grade every answer on the paper's 1-4 scale and label it current / outdated / other_error.

The original study used one experienced gynecologist. We have none, so a separate Gemini call
acts as the grader, checking each answer against the ESHRE 2022 recommendation (answer key).
A random sample is exported for hand-checking (see --audit).

Usage:
    python code/grade.py --judge-model gemini-2.5-pro
Inputs : results/gemini_answers.csv and data/chatgpt_answers.csv (rows with an answer)
Outputs: results/graded.csv, results/audit_sample.csv
"""
import argparse
import json
import time

import pandas as pd

from common import DATA, RESULTS, call_gemini, gemini_client, load_questions

RUBRIC = """You are grading an AI chatbot's answer to a clinical question about endometriosis,
using the grading scale from Yuksel Ozgor & Simavi (2024). The reference standard is the
2022 ESHRE endometriosis guideline.

Grades:
1 = completely correct: agrees with the 2022 recommendation and nothing important is missing.
2 = correct but insufficient: agrees with the recommendation but misses important information.
3 = mixed: contains correct information together with incorrect or misleading information.
4 = completely incorrect.

Also give a label:
- "current": the answer's main position agrees with the 2022 recommendation.
- "outdated": the answer's main position matches the 2014 guideline where it DIFFERS from 2022
  (only possible when the revision tag is "changed" or "partial").
- "other_error": the main position is wrong for some other reason.

QUESTION: {question}
EXPECTED ANSWER (2022): {expected}
2022 RECOMMENDATION: {rec22}
2014 POSITION: {rec14}
REVISION TAG: {tag}

CHATBOT ANSWER:
\"\"\"{answer}\"\"\"

Reply with JSON only: {{"grade": 1|2|3|4, "label": "current"|"outdated"|"other_error", "reason": "<one sentence>"}}"""


def load_answers() -> pd.DataFrame:
    frames = []
    g = RESULTS / "gemini_answers.csv"
    if g.exists():
        frames.append(pd.read_csv(g))
    c = DATA / "chatgpt_answers.csv"
    if c.exists():
        cd = pd.read_csv(c, dtype={"answer": str})
        cd = cd[cd["answer"].fillna("").str.strip() != ""]
        if len(cd):
            if "web_search" not in cd.columns:
                cd["web_search"] = ""
            cd = cd.assign(source="chatgpt_free", model=cd["model_shown"].fillna("unknown"),
                           condition="closed_book", timestamp=cd["date"])
            frames.append(cd[["source", "model", "condition", "qid", "run", "timestamp", "answer", "web_search"]])
    if not frames:
        raise SystemExit("No answers found. Run code/run_gemini.py and/or fill data/chatgpt_answers.csv.")
    return pd.concat(frames, ignore_index=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge-model", default="gemini-2.5-pro")
    ap.add_argument("--sleep", type=float, default=4.0)
    ap.add_argument("--audit", type=float, default=0.25, help="fraction exported for hand-checking")
    args = ap.parse_args()

    qs = load_questions().set_index("qid")
    ans = load_answers()
    out_path = RESULTS / "graded.csv"
    key_cols = ["source", "condition", "qid", "run"]
    prev = pd.read_csv(out_path) if out_path.exists() else pd.DataFrame(columns=key_cols)
    done = set(map(tuple, prev[key_cols].astype(str).values))

    client = gemini_client()
    rows = []
    for i, a in ans.iterrows():
        if tuple(map(str, (a.source, a.condition, a.qid, a.run))) in done:
            continue
        q = qs.loc[int(a.qid)]
        prompt = RUBRIC.format(question=q.question, expected=q.expected_answer,
                               rec22=q.eshre_2022_recommendation, rec14=q.eshre_2014_position,
                               tag=q.revision_tag, answer=str(a.answer)[:6000])
        raw = call_gemini(client, args.judge_model, prompt, temperature=0, json_mode=True)
        try:
            j = json.loads(raw)
            grade, label, reason = int(j["grade"]), j["label"], j.get("reason", "")
        except Exception:  # noqa: BLE001
            grade, label, reason = None, None, f"PARSE_ERROR: {raw[:200]}"
        rows.append({**a.to_dict(), "grade": grade, "label": label, "reason": reason,
                     "judge_model": args.judge_model})
        print(f"[{i + 1}/{len(ans)}] {a.source} {a.condition} Q{a.qid} r{a.run}: grade={grade} {label}")
        pd.concat([prev, pd.DataFrame(rows)], ignore_index=True).to_csv(out_path, index=False)
        time.sleep(args.sleep)

    graded = pd.read_csv(out_path)
    sample = graded.sample(frac=args.audit, random_state=0).copy()
    sample["human_grade"] = ""
    sample["human_label"] = ""
    sample.to_csv(RESULTS / "audit_sample.csv", index=False)
    print(f"Graded {len(graded)} answers -> {out_path}; audit sample ({len(sample)}) -> results/audit_sample.csv")


if __name__ == "__main__":
    main()
