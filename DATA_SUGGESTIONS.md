# Data Suggestions per Test

Theme: **climate change and the environmental state of the Philippines.**
Each test looks at a different part of the environment (air, typhoons, sea, rain, forests,
oceans, food, emissions), so together they still tell one story.

## Main picks

T1 and T2 use the **same data** (Metro Manila daily PM2.5), as in the sample paper, where both
proportion tests use the PSA Labor Force Survey: T1 compares against a published standard, T2
compares two years.

| # | Test | Topic | Suggested data | Source | Effort |
|---|---|---|---|---|---|
| 1 | One proportion | **Air** | ✅ *Done.* Share of 2023–2025 days in Metro Manila with PM2.5 above the WHO 24-hour guideline (15 µg/m³), vs the 1% of days the guideline allows | Open-Meteo Air Quality API (CAMS model, ECMWF); `scripts/prep_T1_T2_pm25.R` | Done |
| 2 | Two proportions | **Air** (same data as T1) | ✅ *Done.* Share of Metro Manila days above the WHO PM2.5 guideline, 2024 vs 2025 | Same file as T1 | Done |
| 3 | One-sample t | **Sea level** | Mean yearly sea-level rise at Manila (South Harbor) compared against the global average of about 3.3 mm/yr (Manila is likely higher because the land is also sinking) | PSMSL tide gauge data | Easy |
| 4 | Two independent samples + F test | **Rainfall & El Niño** | Monthly rainfall in El Niño months vs La Niña months | NOAA CPC Oceanic Niño Index (ONI) + daily precipitation for PH cities from the Open-Meteo Historical API | Easy |
| 5 | Paired | **Forests** | Tree cover loss for the same provinces, 2001–2011 vs 2012–2023 (each province is a pair) | Global Forest Watch subnational download | Easy |
| 6 | ANOVA + Tukey | **Oceans** | Sea surface temperature in four Philippine seas (West Philippine Sea, Philippine Sea, Sulu Sea, Celebes Sea), hot season 2024 — warmer water drives coral bleaching | NOAA OISST via ERDDAP | Medium |
| 7 | Correlation | **Food security** | Annual rainfall anomaly vs palay yield (t/ha), by year or by region | PSA OpenSTAT (palay) + Open-Meteo rainfall | Medium |
| 8 | Regression + prediction interval | **Emissions** | Year → PH CO₂ emissions, predict 2030 and compare with the NDC pledge (75% below business-as-usual) | Our World in Data CO₂ CSV, or Ember power-sector emissions | Easy |

## Backups (if a main pick gives weak or unusable results)

| # | Backup |
|---|---|
| 1 | Share of Manila Bay monitoring stations meeting DENR water-quality standards (EMB reports), or share of reefs in "poor" condition (UP MSI coral surveys) |
| 2 | Share of PAR storms reaching super typhoon strength, 2000–2011 vs 2012–2024 (NOAA IBTrACS; a working version is in commit `00078ef`) |
| 3 | 2024 mean rainfall at one city vs its 1991–2020 normal (Open-Meteo) |
| 4 | PM2.5 in Metro Manila vs Baguio or Cebu (OpenAQ) |
| 5 | Forest cover by region, 2003 vs 2020 (DENR Forest Management Bureau statistics) |
| 6 | Tree cover loss across Luzon, Visayas and Mindanao provinces (same Global Forest Watch data as T5) |
| 7 | Monthly ONI vs rainfall (NOAA CPC + Open-Meteo) |
| 8 | Year → coal share of electricity (Ember), or year → Manila sea level |

## Notes

- **Measured PM2.5 is hard to get:** OpenAQ now needs a free account (API key), and the US Embassy Manila feed on AirNow is gone. T1 therefore uses modeled PM2.5 (CAMS); this is stated as a limitation in the notebook.
- **Data scripts:** each test's download/cleaning lives in `scripts/prep_T#_*.R`, run from the project root.
- **Fits the member split in `TASKS.md`:**
  - A: air (T1–2), sea level (T3)
  - B: rainfall, forests, oceans (T4–6)
  - C: food and emissions (T7–8)
- Save cleaned data to `data/clean/` and record every filter in the notebook (see `NOTEBOOK_FORMAT.md`).
