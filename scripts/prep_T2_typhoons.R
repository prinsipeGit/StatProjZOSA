# T2 data prep: tropical cyclones in the Philippine Area of Responsibility (PAR), 2000-2024
# Source: NOAA IBTrACS v04r01, Western Pacific basin file (ibtracs.WP.list.v04r01.csv)
#   https://www.ncei.noaa.gov/products/international-best-track-archive
# Intensity uses the JMA (Tokyo RSMC) 10-minute sustained wind (TOKYO_WIND, knots),
# the same 10-minute averaging PAGASA uses.
#
# Definitions
#   In PAR       : at least one 6-hourly JMA position inside the PAR polygon
#                  (5N 115E - 15N 115E - 21N 120E - 25N 120E - 25N 135E - 5N 135E)
#   Counted storm: reached tropical storm strength (>= 34 kt, 63 km/h) while inside PAR
#   Super typhoon: peak 10-min wind inside PAR >= 100 kt (185 km/h, PAGASA's threshold)
#
# Output: data/clean/T2_par_cyclones_2000_2024.csv
#   (sid, season, name, max_wind_par_kt, max_wind_par_kmh, super_typhoon, period)
#
# Run from the project root:  Rscript scripts/prep_T2_typhoons.R
# The raw IBTrACS file is ~115 MB, so it is not kept in the repo; it is downloaded to a temp file.

url <- paste0("https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/",
              "v04r01/access/csv/ibtracs.WP.list.v04r01.csv")
raw_file <- Sys.getenv("IBTRACS_FILE", file.path(tempdir(), "ibtracs.WP.list.v04r01.csv"))
if (!file.exists(raw_file)) {
  options(timeout = 3600)
  download.file(url, raw_file, mode = "wb")
}
dir.create("data/clean", showWarnings = FALSE, recursive = TRUE)

cols <- c("SID", "SEASON", "NAME", "ISO_TIME", "TRACK_TYPE", "LAT", "LON", "TOKYO_WIND")
hdr  <- names(read.csv(raw_file, nrows = 1))
keep <- ifelse(hdr %in% cols, NA, "NULL")              # read only the columns we need
ib   <- read.csv(raw_file, skip = 2, header = FALSE, col.names = hdr,
                 colClasses = keep, na.strings = c(" ", ""), strip.white = TRUE)

ib <- subset(ib, TRACK_TYPE == "main" & SEASON >= 2000 & SEASON <= 2024)
ib$LAT <- as.numeric(ib$LAT); ib$LON <- as.numeric(ib$LON)
ib$TOKYO_WIND <- as.numeric(ib$TOKYO_WIND)

# Point-in-polygon (ray casting) for the PAR boundary
par_lat <- c(5, 15, 21, 25, 25, 5)
par_lon <- c(115, 115, 120, 120, 135, 135)
in_par <- function(lat, lon) {
  inside <- rep(FALSE, length(lat))
  j <- length(par_lat)
  for (i in seq_along(par_lat)) {
    cross <- ((par_lat[i] > lat) != (par_lat[j] > lat)) &
      (lon < (par_lon[j] - par_lon[i]) * (lat - par_lat[i]) / (par_lat[j] - par_lat[i]) + par_lon[i])
    inside <- xor(inside, cross)
    j <- i
  }
  inside
}
ib$in_par <- in_par(ib$LAT, ib$LON)

par_pts <- subset(ib, in_par & !is.na(TOKYO_WIND))
storms <- aggregate(TOKYO_WIND ~ SID + SEASON + NAME, data = par_pts, FUN = max)
names(storms) <- c("sid", "season", "name", "max_wind_par_kt")
storms <- subset(storms, max_wind_par_kt >= 34)          # tropical storm or stronger inside PAR
storms <- storms[order(storms$sid), ]

storms$max_wind_par_kmh <- round(storms$max_wind_par_kt * 1.852)
storms$super_typhoon    <- as.integer(storms$max_wind_par_kt >= 100)
storms$period <- ifelse(storms$season <= 2011, "2000-2011", "2012-2024")

write.csv(storms, "data/clean/T2_par_cyclones_2000_2024.csv", row.names = FALSE)
cat("Saved", nrow(storms), "storms\n")
print(table(storms$period, storms$super_typhoon, dnn = c("period", "super_typhoon")))
