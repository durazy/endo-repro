"""Speed up collecting free ChatGPT answers by hand (free ChatGPT has no API).

For each unanswered (qid, run) row in data/chatgpt_answers.csv:
  1. the question is copied to your clipboard,
  2. you open a NEW ChatGPT chat, paste it (Ctrl+V), and send,
  3. copy ChatGPT's full answer (the copy icon under the reply),
  4. press Enter here: the answer is read from the clipboard and saved,
  5. answer y/n: did ChatGPT show web sources (it may search the web on its own).

Type 's' + Enter to skip a question, 'q' + Enter to quit (progress is saved after every answer).
Run 1 for all 40 questions comes first, then run 2.

Usage: python code/chatgpt_helper.py
"""
import datetime as dt
import tkinter as tk

import pandas as pd

from common import DATA, load_questions

CSV = DATA / "chatgpt_answers.csv"


def main():
    root = tk.Tk()
    root.withdraw()

    def set_clip(text):
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()

    def get_clip():
        root.update()
        try:
            return root.clipboard_get()
        except tk.TclError:
            return ""

    qs = load_questions().set_index("qid")
    df = pd.read_csv(CSV, dtype=str).fillna("")
    if "web_search" not in df.columns:
        df["web_search"] = ""
    model = input("Model name ChatGPT shows (e.g. GPT-5.x), then Enter: ").strip() or "unknown"
    today = dt.date.today().isoformat()

    todo = df[df["answer"].str.strip() == ""].sort_values(
        ["run", "qid"], key=lambda s: s.astype(int)).index
    print(f"{len(todo)} answers left.\n")
    for k, i in enumerate(todo, 1):
        qid, run = int(df.at[i, "qid"]), df.at[i, "run"]
        question = qs.loc[qid, "question"]
        set_clip(question)
        print(f"[{k}/{len(todo)}] Run {run}, Q{qid} copied to clipboard. Paste it into a NEW chat.")
        print(f"   {question[:110]}{'...' if len(question) > 110 else ''}")
        cmd = input("   Copy ChatGPT's answer, then press Enter (s=skip, q=quit): ").strip().lower()
        if cmd == "q":
            break
        if cmd == "s":
            continue
        answer = get_clip()
        if not answer or answer.strip() == question.strip():
            input("   Clipboard still has the question. Copy the ANSWER, then press Enter: ")
            answer = get_clip()
        if not answer or answer.strip() == question.strip():
            print("   No answer captured, skipping. Rerun later to fill it.")
            continue
        ws = input("   Did ChatGPT show web sources / search? (y/n): ").strip().lower()
        df.at[i, "answer"], df.at[i, "model_shown"], df.at[i, "date"] = answer, model, today
        df.at[i, "web_search"] = "yes" if ws.startswith("y") else "no"
        df.to_csv(CSV, index=False)
        print(f"   saved ({len(answer)} chars)\n")
    left = (df["answer"].str.strip() == "").sum()
    print(f"Saved to {CSV}. {left} answers still empty.")


if __name__ == "__main__":
    main()
