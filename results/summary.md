# Results summary

Excluded rows (see results/exclusions.csv): 1

## Grader check

Hand-reviewed 24 answers (all run-1 answers to the 8 changed/partially changed questions). Exact grade agreement with the LLM grader: 92%, Cohen's kappa 0.47. Human grades replace LLM grades in the corrected tables.

## Table 1 comparison (ESHRE questions, run 1) -- human-corrected

| setting                           |   n |   grade1 |   grade2 |   grade3 |   grade4 |   pct_grade1 |   ci_low |   ci_high |   reproducibility_pct |   repro_n |   outdated_answers |
|:----------------------------------|----:|---------:|---------:|---------:|---------:|-------------:|---------:|----------:|----------------------:|----------:|-------------------:|
| Paper: ChatGPT free, 2023         |  40 |       27 |        7 |        6 |        0 |         67.5 |     52   |      79.9 |                  70   |        40 |                nan |
| chatgpt_free (default_web_search) |  40 |       39 |        0 |        1 |        0 |         97.5 |     87.1 |      99.6 |                 100   |        39 |                  1 |
| gemini (closed_book)              |  40 |       37 |        2 |        1 |        0 |         92.5 |     80.1 |      97.4 |                  97.5 |        40 |                  1 |
| gemini (guideline)                |  40 |       40 |        0 |        0 |        0 |        100   |     91.2 |     100   |                 100   |        40 |                  0 |

## Same table, LLM grader only (before human review)

| setting                           |   n |   grade1 |   grade2 |   grade3 |   grade4 |   pct_grade1 |   ci_low |   ci_high |   reproducibility_pct |   repro_n |   outdated_answers |
|:----------------------------------|----:|---------:|---------:|---------:|---------:|-------------:|---------:|----------:|----------------------:|----------:|-------------------:|
| Paper: ChatGPT free, 2023         |  40 |       27 |        7 |        6 |        0 |         67.5 |     52   |      79.9 |                  70   |        40 |                nan |
| chatgpt_free (default_web_search) |  40 |       40 |        0 |        0 |        0 |        100   |     91.2 |     100   |                 100   |        39 |                  0 |
| gemini (closed_book)              |  40 |       38 |        1 |        1 |        0 |         95   |     83.5 |      98.6 |                  97.5 |        40 |                  0 |
| gemini (guideline)                |  40 |       40 |        0 |        0 |        0 |        100   |     91.2 |     100   |                 100   |        40 |                  0 |

## By revision group (run 1)

stable = unchanged since 2014; post-2014 = changed, partially changed, or new in 2022.

| setting                           | group     |   n |   grade1 |   pct_grade1 |   ci_low |   ci_high |
|:----------------------------------|:----------|----:|---------:|-------------:|---------:|----------:|
| chatgpt_free (default_web_search) | post-2014 |  19 |       18 |         94.7 |     75.4 |      99.1 |
| chatgpt_free (default_web_search) | stable    |  21 |       21 |        100   |     84.5 |     100   |
| gemini (closed_book)              | post-2014 |  19 |       16 |         84.2 |     62.4 |      94.5 |
| gemini (closed_book)              | stable    |  21 |       21 |        100   |     84.5 |     100   |
| gemini (guideline)                | post-2014 |  19 |       19 |        100   |     83.2 |     100   |
| gemini (guideline)                | stable    |  21 |       21 |        100   |     84.5 |     100   |

## Changed / partially changed questions (grade, run 1)

|                 |   chatgpt_free (default_web_search) |   gemini (closed_book) |   gemini (guideline) |
|:----------------|------------------------------------:|-----------------------:|---------------------:|
| (2, 'partial')  |                                   1 |                      1 |                    1 |
| (8, 'changed')  |                                   1 |                      2 |                    1 |
| (9, 'changed')  |                                   1 |                      1 |                    1 |
| (12, 'partial') |                                   1 |                      1 |                    1 |
| (26, 'changed') |                                   1 |                      1 |                    1 |
| (27, 'partial') |                                   1 |                      1 |                    1 |
| (38, 'partial') |                                   1 |                      3 |                    1 |
| (40, 'changed') |                                   3 |                      1 |                    1 |

## Human-reviewed answers labelled outdated

| source       | condition          |   qid |   run |   human_grade |
|:-------------|:-------------------|------:|------:|--------------:|
| gemini       | closed_book        |     8 |     1 |             2 |
| chatgpt_free | default_web_search |    40 |     1 |             3 |
