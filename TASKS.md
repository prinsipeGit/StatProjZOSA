# Task Distribution — 3 Members

Theme: **climate change and the environmental state of the Philippines**
Rules that apply to everyone: α = 0.05, 95% CIs, every test ends with **Conclusion + Recommendation**.

The 8 tests are split so each person owns one coherent "story", plus one report-wide job.
Workload is balanced by difficulty, not just count (ANOVA + Tukey and regression + prediction
interval are the heaviest). Datasets per test are in `DATA_SUGGESTIONS.md` (main pick + backup).

---

## Member A — Air, storms and sea

| # | Test | Topic (main pick) |
|---|---|---|
| 1 | One proportion (z) | Air: share of 2024 Metro Manila days with PM2.5 above the WHO guideline |
| 2 | Two proportions (z) | Typhoons: share of PAR cyclones reaching super typhoon strength, 2000–2011 vs 2012–2024 |
| 3 | One-sample t | Sea level: Manila's yearly sea-level rise vs the ~3.3 mm/yr global average |

**Report-wide job:** Introduction, background & RRL
- Statement of the problem, objectives, scope & limitations
- RRL on PH climate change and environment (air quality, typhoons, sea-level rise, El Niño, forests, emissions)
- Bibliography (collect citations from B and C too)

---

## Member B — Rain, forests and oceans

| # | Test | Topic (main pick) |
|---|---|---|
| 4 | Two independent samples + F-test/Levene | Rainfall in El Niño vs La Niña months |
| 5 | Paired t | Tree cover loss per province, 2001–2011 vs 2012–2023 |
| 6 | One-way ANOVA (CRD) + Tukey HSD | Sea surface temperature across four Philippine seas, hot season 2024 |

**Report-wide job:** Data & Methodology section
- Describe every data source and how it was downloaded
- Explain cleaning steps and missing-data handling
- Assumption checks write-up (normality, equal variance) — shared table for all 8 tests

---

## Member C — Food and emissions

| # | Test | Topic (main pick) |
|---|---|---|
| 7 | Correlation + significance + Fisher-z CI | Rainfall anomaly vs palay yield |
| 8 | Simple linear regression + CIs + prediction interval | Year → PH CO₂ emissions, predict 2030 vs the NDC target |

**Report-wide jobs** (fewer tests, so two jobs)
1. **Format keeper** — make sure all 8 notebooks follow `NOTEBOOK_FORMAT.md` (same headings, rounding, chart style) before they go into the report
2. **Final assembly** — overall Summary of Findings, consolidated Recommendations, formatting, PDF export, final zip (report + data + computations)

---

## What every test owner does for each of their tests
1. Get the data (see `DATA_SUGGESTIONS.md`), save the cleaned file to `data/clean/`
2. Do the analysis in one notebook per test, following `NOTEBOOK_FORMAT.md`
   (R: copy `notebook/TEMPLATE.Rmd`; Excel: one sheet per test with the same sections)
3. Make 1 chart (e.g. bar/box plot, scatter with fit line)
4. Write **Conclusion** and **Recommendation**

## Peer review rotation (catch errors before submission)
- A reviews B's tests
- B reviews C's tests
- C reviews A's tests

The reviewer re-runs the notebook and checks the numbers, decision and wording.

## Suggested timeline
| Phase | Work | Who |
|---|---|---|
| 1 | Collect and clean data for own tests (switch to backup if data is unusable) | All |
| 2 | Do own analysis + charts in the shared notebook format | All |
| 3 | Draft own test sections + report-wide job | All |
| 4 | Peer review rotation, fix issues | All |
| 5 | Assemble, add member names, export PDF, print hard copy, zip | C (A & B proofread) |
