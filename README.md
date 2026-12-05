# Do chatbots still miss the endometriosis guideline? A reproduction of Yuksel Ozgor & Simavi (2024)

Course final project (Fall 2026, Instructor: Nan Jiang). Author: Daniel Duru.

## The paper

Yuksel Ozgor B., Simavi M.A. *Accuracy and reproducibility of ChatGPT's free version answers about endometriosis.* Int J Gynecol Obstet. 2024;165(2):691–695. [doi:10.1002/ijgo.15309](https://doi.org/10.1002/ijgo.15309)

The authors asked free ChatGPT 81 patient FAQs and 40 questions written from the ESHRE endometriosis guideline, each twice, and had a gynecologist grade every answer 1–4. ChatGPT answered 91.4% of FAQs completely correctly but only **67.5% of the guideline questions**, which were also the least reproducible (**70%**).

## The result we reproduce

The ESHRE row of the paper's **Table 1** (27/40 grade 1, 7 grade 2, 6 grade 3, 0 grade 4) and the ESHRE reproducibility rate in **Figure 2** (70%), using the paper's exact 40 questions from its supplementary Data S1.

## Our change

The paper never names the ChatGPT model or the guideline edition. Free ChatGPT in 2023 ran GPT-3.5 (knowledge cutoff September 2021), but the 40 questions follow the **2022** ESHRE guideline, which revised the 2014 version. We tag each question by how the guideline changed (`data/eshre_questions_tagged.csv`):

| Tag | n | Meaning |
|---|---|---|
| unchanged | 21 | Same position in 2014 and 2022 |
| changed | 4 | Position reversed or materially changed (Q8, Q9, Q26 are on ESHRE's own list of changes) |
| partial | 4 | Same direction, but details changed |
| new | 11 | Not covered in 2014 (e.g. adolescents, pregnancy) |

We then test whether errors concentrate on the 19 post-2014 questions, and whether pasting the matching 2022 recommendation into the prompt fixes them.

## Repository layout

```
code/      common.py, run_gemini.py, chatgpt_helper.py, grade.py, analyze.py
data/      eshre_questions_tagged.csv  (40 questions, 2022 answer key, 2014 position, tag)
           chatgpt_answers.csv         (free ChatGPT answers, collected by hand)
results/   raw answers, grades, human review, exclusions, summary tables and figures
poster/    poster PDF
report/    2-page report PDF (Duru_endometriosis-llm_2page_report.pdf)
```

## Implementation

- **Models:** ChatGPT Free (web, logged in, Temporary Chat; default model GPT-6 Luna per OpenAI's Oct 2026 release notes), collected with `code/chatgpt_helper.py`; Gemini `gemini-3.5-flash` via Vertex AI (global). Grader: `gemini-3.7-flash`.
- **Conditions:** Gemini (A) `closed_book`: the question exactly as in the paper; Gemini (C) `guideline`: the matching ESHRE 2022 recommendation placed above the question. ChatGPT runs as a user would (`default_web_search`): it showed web sources on all 80 answers.
- **Runs:** every question asked twice, each in a fresh chat / independent API call.
- **Grading:** the paper's 1–4 scale. The paper used one gynecologist; we use a separate Gemini call as grader, checking each answer against the 2022 recommendation, plus a label (`current` / `outdated` / `other_error`). All run-1 answers to the 8 changed/partially changed questions (24 answers) are hand-reviewed against the guideline text (`results/human_review.csv`); human grades replace the LLM grades there, and agreement is reported. Reproducibility always compares both runs under the same (LLM) grader.
- **Metrics:** % grade 1 on run 1 with Wilson 95% CIs; reproducibility = % of questions with the same grade in both runs (paper's definition); outdated-answer count.

## How to reproduce

```bash
pip install -r requirements.txt
export GEMINI_API_KEY=...            # free key: https://aistudio.google.com/apikey
python code/run_gemini.py --model gemini-3.5-flash      # 160 calls
python code/chatgpt_helper.py                           # free ChatGPT by hand (no API), see below
python code/grade.py --judge-model gemini-3.7-flash     # grades all 240 answers
# hand-review: fill human_grade / human_label in results/human_review.csv
python code/analyze.py                                  # tables + figures in results/
```

**Free ChatGPT protocol:** logged-in free account, custom instructions cleared, every question in a new Temporary Chat (no memory), default mode (no Think button). `chatgpt_helper.py` copies each question to the clipboard and saves the copied answer, plus whether ChatGPT showed web sources. Each question is asked twice, in separate chats.

**Compute:** no GPU. The Gemini free tier allows ~20 requests/day per model, so we ran through Vertex AI (Google Cloud) with `GOOGLE_GENAI_USE_VERTEXAI=true`, `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION=global`; total cost was well under $5. A laptop with Python 3.10+ and an internet connection. Model names change over time; if a name is rejected, pick a current one in Google AI Studio. Scripts resume where they stopped if rate-limited.

## Results

On the paper's exact 40 ESHRE questions (run 1; human grades applied to the 24 hand-reviewed answers):

| Setting | Grade 1 / 2 / 3 / 4 | % grade 1 [95% CI] | Reproducibility |
|---|---|---|---|
| Paper: ChatGPT free (2023) | 27 / 7 / 6 / 0 | 67.5 [52.0–79.9] | 70% |
| Ours: ChatGPT Free, web search (2026) | 39 / 0 / 1 / 0 | 97.5 [87.1–99.6] | 100% (39 Qs) |
| Ours: Gemini 3.5 Flash, closed-book | 37 / 2 / 1 / 0 | 92.5 [80.1–97.4] | 97.5% |
| Ours: Gemini 3.5 Flash + 2022 recommendation | 40 / 0 / 0 / 0 | 100 [91.2–100] | 100% |

![Fully correct vs the paper](results/fig1_grade1_vs_paper.png)
![By revision group](results/fig2_by_revision_group.png)

- Every system answered all 21 questions **unchanged since 2014** fully correctly; every imperfect answer fell on the 19 **post-2014** questions (Gemini closed-book 84.2%, ChatGPT 94.7%).
- Two answers were **outdated** (matched the 2014 position): Gemini closed-book on Q8 (laparoscopy framing) and ChatGPT on Q40 (ovarian cancer risk), the latter despite web search.
- The LLM grader agreed with the human review on 22/24 answers (92%); both disagreements were outdated answers it had scored as fully correct.
- Details: `results/summary.md`, `results/table1_comparison.csv`, `results/by_group.csv`.

## Conclusion

The paper's guideline result does not reproduce: on identical questions, 2026 chatbots score 92.5–100% (vs 67.5%) and are far more consistent. The errors that remain concentrate on recommendations changed or added in 2022, consistent with outdated training knowledge, but the sample is small. Near-ceiling scores also reflect question wording that restates the recommendation and a lenient automated grader; a 2026 study using harder questions and expert raters found ~68–76% guideline reliability (Riemma et al.). Model version, retrieval and grading must be reported for such evaluations to stay interpretable.

## Limitations

- An LLM grader replaces the paper's gynecologist; we report agreement with hand-checked grades but this is not a clinical review.
- Revision tags come from comparing the 2014 and 2022 guideline texts; only Q8, Q9 and Q26 map directly onto ESHRE's published list of changes.
- One ChatGPT answer (Q34 run 2) was a collection error (Q33's answer saved under Q34) and is excluded (`results/exclusions.csv`).
- 40 questions give wide confidence intervals; group comparisons (19 vs 21 questions) are exploratory.
- Today's models differ from the 2023 model the paper tested, so a gap from the paper may reflect model change rather than a failed reproduction.

## References

1. Yuksel Ozgor B, Simavi MA. Accuracy and reproducibility of ChatGPT's free version answers about endometriosis. *Int J Gynecol Obstet.* 2024;165(2):691–695.
2. Becker CM et al. ESHRE guideline: endometriosis. *Hum Reprod Open.* 2022;2022(2):hoac009.
3. Dunselman GAJ et al. ESHRE guideline: management of women with endometriosis. *Hum Reprod.* 2014;29(3):400–412.
4. Riemma G et al. Can AI speak endo? Large language models against ESHRE endometriosis guidelines. *Hum Reprod.* 2026;41(9):1544.
5. Bicknell BT et al. ChatGPT-4 Omni performance in USMLE disciplines and clinical skills: comparative analysis. *JMIR Med Educ.* 2024.

## Acknowledgements

Course final project, Fall 2026, Instructor: Nan Jiang. Questions are from the paper's open-access supplementary material (Data S1), used with attribution.
