# T1 + T2 data prep: Metro Manila daily PM2.5, 2023-2025 (same data for both proportion tests)
# Source: Open-Meteo Air Quality API (CAMS global atmospheric composition, ECMWF)
#   Grid point nearest Manila City Hall (14.5995 N, 120.9842 E), hourly PM2.5 in ug/m3, Asia/Manila time.
# Output: data/clean/T1_T2_manila_pm25_daily_2023_2025.csv  (date, year, pm25_mean, hours, exceeds_who)
#   T1 uses all three years; T2 compares 2024 with 2025.
#
# Run from the project root:  Rscript scripts/prep_T1_T2_pm25.R

raw_file <- "data/raw/manila_pm25_hourly_2023_2025.csv"
url <- paste0(
  "https://air-quality-api.open-meteo.com/v1/air-quality",
  "?latitude=14.5995&longitude=120.9842&hourly=pm2_5",
  "&start_date=2023-01-01&end_date=2025-12-31",
  "&timezone=Asia%2FManila&format=csv"
)
dir.create("data/raw", showWarnings = FALSE, recursive = TRUE)
dir.create("data/clean", showWarnings = FALSE, recursive = TRUE)
if (!file.exists(raw_file)) download.file(url, raw_file, quiet = TRUE)

# First 3 lines are location metadata + a blank line
h <- read.csv(raw_file, skip = 3, col.names = c("time", "pm25"))
h$date <- as.Date(substr(h$time, 1, 10))

daily <- aggregate(pm25 ~ date, data = h, FUN = function(x) c(mean = mean(x), n = length(x)))
daily <- data.frame(
  date      = daily$date,
  year      = as.integer(format(daily$date, "%Y")),
  pm25_mean = round(daily$pm25[, "mean"], 3),
  hours     = daily$pm25[, "n"]
)
# Keep only complete days (all 24 hours present)
daily <- subset(daily, hours == 24)

# WHO 2021 Air Quality Guideline, 24-hour PM2.5 = 15 ug/m3
daily$exceeds_who <- as.integer(daily$pm25_mean > 15)

write.csv(daily, "data/clean/T1_T2_manila_pm25_daily_2023_2025.csv", row.names = FALSE)
cat("Saved", nrow(daily), "days;", sum(daily$exceeds_who), "above 15 ug/m3\n")
print(table(year = daily$year, above_15 = daily$exceeds_who))
