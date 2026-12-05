# Too Hot to Handle? A Statistical Analysis of Rising Heat in the Philippines

Theme: Is the Philippines getting hotter, where is it worst, and what drives it?
All tests use α = 0.05 and 95% confidence intervals. Every section ends with Conclusion + Recommendation.

## Data sources (live data)

| Source | What | Used for |
|---|---|---|
| PAGASA synoptic stations (hourly + daily obs, via NOAA ISD / Meteostat) | NAIA-Pasay, Laoag, Tuguegarao, Puerto Princesa, Mactan-Cebu, Davao | Heat index, Tmax, trend |
| Open-Meteo Historical API (ERA5 reanalysis, ECMWF) | 15 cities, daily 1991–2024 | Paired test (decade comparison) |
| Ember monthly electricity data (compiled from DOE) | PH monthly electricity demand, 2017–2026 | Correlation (heat vs power demand) |
| NOAA Climate Prediction Center | Oceanic Niño Index (ONI) | Background / RRL (El Niño 2023–24) |

Heat index = NOAA/Rothfusz formula (the one PAGASA uses). PAGASA "Danger" level = 42–51 °C.

## Test plan (preliminary results from the feasibility run)

| # | Test | Question | Preliminary result |
|---|---|---|---|
| 1 | One proportion (z) | Was the share of "danger" heat-index days at NAIA in Mar–May 2024 higher than the 2011–2020 baseline (17.6%)? | 42/92 = 45.7% → significant |
| 2 | Two proportions (z) | Are danger days more common in hot seasons 2021–2025 than in 2011–2015? | 165/460 vs 57/460 → significant |
| 3 | One-sample t | Was NAIA's mean daily Tmax in April 2024 above its April normal (34.3 °C)? | mean 36.2 °C, n = 30 → significant |
| 4 | Two independent samples + F-test / Levene | Daily max heat index, Mar–May 2024: NAIA (Metro Manila) vs Mactan (Cebu) | means ≈ 41.1 vs 36.9 °C |
| 5 | Related (paired) samples | 15 PH cities: mean temperature 1991–2000 vs 2015–2024 (same city = pair) | +0.63 °C, t = 5.5 → significant |
| 6 | One-way ANOVA (CRD) + Tukey HSD | Daily max heat index, Mar–May 2024, across 5 stations (Luzon, Palawan, Visayas, Mindanao) | F large → significant |
| 7 | Correlation + significance + CI (Fisher z) | 2024 monthly: NAIA mean temperature vs PH electricity demand (GWh/day, Ember/DOE) | r ≈ 0.82, n = 12, p ≈ 0.001 |
| 8 | Simple linear regression + CIs + prediction interval | Year → NAIA annual mean Tmax (2007–2025); predict 2030 | +0.62 °C/decade, r = 0.70; 2030 ≈ 33.2 °C |

## Recommendation themes
DepEd class-suspension thresholds and school calendar (dry-season break), DOLE heat-stress advisories
for outdoor workers, LGU cooling centers, urban greening for Metro Manila heat island, El Niño
early-warning use for health and water planning.

## Deliverables
- `data/` raw + cleaned data, `analysis.xlsx` (computations), R script (cross-check)
- Report (PDF + hard copy), with charts, RRL, bibliography, group member names
- Zip: report + data/computations
