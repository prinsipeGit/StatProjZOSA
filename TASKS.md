# Task Distribution — 3 Members

Project: *Too Hot to Handle? A Statistical Analysis of Rising Heat in the Philippines*
Rules that apply to everyone: α = 0.05, 95% CIs, every test section ends with **Conclusion + Recommendation**.

The 8 tests are split so each person owns one coherent "story" and one main dataset,
plus one report-wide job. Test workload is balanced by difficulty, not just count
(ANOVA + Tukey and regression + prediction interval are the heaviest).

---

## Member A — "Is it getting worse at NAIA?" (Heat-index days & Tmax)

**Tests**
| # | Test | Data |
|---|---|---|
| 1 | One proportion (z): danger HI days, Mar–May 2024 vs 17.6% baseline | `data/clean/naia_hotseason_hi.csv` |
| 2 | Two proportions (z): danger days 2021–25 vs 2011–15 | `data/clean/naia_hotseason_hi.csv` |
| 3 | One-sample t: April 2024 mean Tmax vs 34.3 °C normal | `data/clean/naia_daily.csv` |

**Report-wide job:** Introduction, background & RRL
- Statement of the problem, objectives, scope & limitations
- RRL: PAGASA heat-index levels, NOAA/Rothfusz formula, 2023–24 El Niño (ONI from `data/raw/oni.txt`), PH heat-related school suspensions / health news
- Bibliography (collect citations from B and C too)

---

## Member B — "Where is it worst?" (Comparing places)

**Tests**
| # | Test | Data |
|---|---|---|
| 4 | Two independent samples + F-test/Levene: NAIA vs Mactan daily max HI, Mar–May 2024 | `data/clean/stations_2024_hotseason_hi.csv` |
| 5 | Paired t: 15 cities, 1991–2000 vs 2015–2024 mean temp | `data/clean/cities_annual_mean_temp.csv` |
| 6 | One-way ANOVA (CRD) + Tukey HSD: 5 stations, daily max HI | `data/clean/stations_2024_hotseason_hi.csv` |

**Report-wide job:** Data & Methodology section
- Describe every data source (PAGASA/NOAA ISD, Open-Meteo ERA5, Ember/DOE, NOAA CPC)
- Explain cleaning steps (`scripts/fetch_data.py`, `scripts/prepare_data.py`), heat-index computation, missing-data handling
- Assumption checks write-up (normality, equal variance) — shared table for all 8 tests

---

## Member C — "What drives it and where is it heading?" (Relationships & forecast)

**Tests**
| # | Test | Data |
|---|---|---|
| 7 | Correlation + significance + Fisher-z CI: NAIA temp vs PH electricity demand (2024 monthly) | `data/clean/ph_demand_2024.csv` |
| 8 | Simple linear regression + CIs + prediction interval: year → NAIA annual Tmax, predict 2030 | `data/clean/naia_daily.csv` |

**Report-wide jobs** (fewer tests, so two jobs)
1. **Format keeper** — make sure all 8 notebooks follow `NOTEBOOK_FORMAT.md` (same headings, rounding, chart style) before they go into the report
2. **Final assembly** — overall Summary of Findings, consolidated Recommendations (DepEd, DOLE, LGU cooling centers, urban greening, El Niño early warning), formatting, PDF export, final zip (report + data + computations)

---

## What every test owner does for each of their tests
1. Do the analysis yourself in one notebook per test, following `NOTEBOOK_FORMAT.md`
   (R: copy `notebook/TEMPLATE.Rmd`; Excel: one sheet per test with the same sections)
2. Make 1 chart (e.g. bar/box plot, scatter with fit line)
3. Fill in section 9: compare your numbers against the matching sheet in `analysis.xlsx` and explain any mismatch
4. Write **Conclusion** and **Recommendation**

## Peer review rotation (catch errors before submission)
- A reviews B's sections
- B reviews C's sections
- C reviews A's sections

## Suggested timeline
| Phase | Work | Who |
|---|---|---|
| 1 | Do own analysis + charts in the shared notebook format | All |
| 2 | Check own results against `analysis.xlsx`, resolve mismatches | All |
| 3 | Draft own test sections + report-wide job | All |
| 4 | Peer review rotation | All |
| 5 | Assemble, add member names, export PDF, print hard copy, zip | C (A & B proofread) |
