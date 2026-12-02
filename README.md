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
code/      common.py, run_gemini.py, grade.py, analyze.py
data/      eshre_questions_tagged.csv  (40 questions, 2022 answer key, 2014 position, tag)
           chatgpt_answers.csv         (free ChatGPT answers, collected by hand)
results/   raw answers, grades, summary tables and figures
poster/    poster PDF
report/    2-page report PDF
```

## Implementation

- **Models:** free ChatGPT (web, same tier as the paper, answers pasted into `data/chatgpt_answers.csv`) and Gemini via API.
- **Conditions:** (A) `closed_book`: the question exactly as in the paper; (C) `guideline`: the matching ESHRE 2022 recommendation placed above the question (Gemini only).
- **Runs:** every question asked twice, each in a fresh chat / independent API call.
- **Grading:** the paper's 1–4 scale. The paper used one gynecologist; we use a separate Gemini call as grader, checking each answer against the 2022 recommendation, plus a label (`current` / `outdated` / `other_error`). A random 25% sample is hand-checked (`results/audit_sample.csv`) and agreement is reported.
- **Metrics:** % grade 1 on run 1 with Wilson 95% CIs; reproducibility = % of questions with the same grade in both runs (paper's definition); outdated-answer count.

## How to reproduce

```bash
pip install -r requirements.txt
export GEMINI_API_KEY=...            # free key: https://aistudio.google.com/apikey
python code/run_gemini.py --model gemini-2.5-flash      # 160 calls, ~15 min on the free tier
# collect free ChatGPT answers by hand into data/chatgpt_answers.csv (see below)
python code/grade.py --judge-model gemini-2.5-pro       # grades every answer (~250 calls)
python code/analyze.py                                  # tables + figures in results/
```

**Free ChatGPT protocol:** for each question, open a new chat (logged in, no memory/custom instructions), paste the question exactly as written in `data/eshre_questions_tagged.csv`, copy the full answer into the matching `qid`/`run` row, and record the model name shown and the date. Repeat in a second new chat for run 2.

**Compute:** no GPU. A laptop with Python 3.10+ and an internet connection. Model names change over time; if a name is rejected, pick a current one in Google AI Studio. Scripts resume where they stopped if rate-limited.

## Results

_Filled in after the runs: see `results/summary.md`, `results/fig1_grade1_vs_paper.png`, `results/fig2_by_revision_group.png`._

| Setting | Grade 1 (of 40) | % grade 1 | Reproducibility |
|---|---|---|---|
| Paper: ChatGPT free (2023) | 27 | 67.5% | 70% |
| Ours: ChatGPT free, closed-book | | | |
| Ours: Gemini, closed-book | | | |
| Ours: Gemini, guideline in prompt | | | |

## Conclusion

_To be written after the runs._

## Limitations

- An LLM grader replaces the paper's gynecologist; we report agreement with hand-checked grades but this is not a clinical review.
- Revision tags come from comparing the 2014 and 2022 guideline texts; only Q8, Q9 and Q26 map directly onto ESHRE's published list of changes.
- 40 questions give wide confidence intervals; group comparisons (19 vs 21 questions) are exploratory.
- Today's models differ from the 2023 model the paper tested, so a gap from the paper may reflect model change rather than a failed reproduction.

## References

1. Yuksel Ozgor B, Simavi MA. Accuracy and reproducibility of ChatGPT's free version answers about endometriosis. *Int J Gynecol Obstet.* 2024;165(2):691–695.
2. Becker CM et al. ESHRE guideline: endometriosis. *Hum Reprod Open.* 2022;2022(2):hoac009.
3. Dunselman GAJ et al. ESHRE guideline: management of women with endometriosis. *Hum Reprod.* 2014;29(3):400–412.

## Acknowledgements

Course final project, Fall 2026, Instructor: Nan Jiang. Questions are from the paper's open-access supplementary material (Data S1), used with attribution.
