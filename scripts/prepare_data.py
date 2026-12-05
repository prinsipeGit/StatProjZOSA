"""Turn raw downloads (data/raw) into the tidy tables used by the workbook (data/clean)."""
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
CLEAN.mkdir(parents=True, exist_ok=True)

HOURLY_COLS = "date,hour,temp,dwpt,rhum,prcp,snow,wdir,wspd,wpgt,pres,tsun,coco".split(",")
DAILY_COLS = "date,tavg,tmin,tmax,prcp,snow,wdir,wspd,wpgt,pres,tsun".split(",")
STATIONS = {
    "98429_naia_pasay": "NAIA (Pasay, Metro Manila)",
    "98233_tuguegarao": "Tuguegarao (Cagayan)",
    "98618_puerto_princesa": "Puerto Princesa (Palawan)",
    "98646_mactan_cebu": "Mactan (Cebu)",
    "98753_davao": "Davao City",
}


def heat_index_c(t_c, rh):
    """NOAA Rothfusz regression (used by PAGASA). Input/output in deg C."""
    t = t_c * 9 / 5 + 32
    simple = 0.5 * (t + 61.0 + (t - 68.0) * 1.2 + rh * 0.094)
    hi = (-42.379 + 2.04901523 * t + 10.14333127 * rh - 0.22475541 * t * rh
          - 6.83783e-3 * t ** 2 - 5.481717e-2 * rh ** 2 + 1.22874e-3 * t ** 2 * rh
          + 8.5282e-4 * t * rh ** 2 - 1.99e-6 * t ** 2 * rh ** 2)
    adj_dry = ((13 - rh) / 4) * np.sqrt(np.clip((17 - np.abs(t - 95)) / 17, 0, None))
    adj_wet = ((rh - 85) / 10) * ((87 - t) / 5)
    hi = np.where((rh < 13) & (t >= 80) & (t <= 112), hi - adj_dry, hi)
    hi = np.where((rh > 85) & (t >= 80) & (t <= 87), hi + adj_wet, hi)
    hi = np.where((simple + t) / 2 < 80, simple, hi)
    return (hi - 32) * 5 / 9


def station_daily_hi(key):
    """Daily max heat index (local time, UTC+8) from hourly obs; days with >=18 hourly obs only."""
    h = pd.read_csv(RAW / "stations" / f"hourly_{key}.csv.gz", names=HOURLY_COLS,
                    usecols=["date", "hour", "temp", "rhum"])
    h = h.dropna(subset=["temp", "rhum"])
    h["ts"] = pd.to_datetime(h.date) + pd.to_timedelta(h.hour + 8, unit="h")
    h["hi"] = heat_index_c(h.temp.to_numpy(), h.rhum.to_numpy())
    d = h.groupby(h.ts.dt.normalize()).agg(max_hi=("hi", "max"), max_temp=("temp", "max"),
                                           n_obs=("hi", "size"))
    return d[d.n_obs >= 18]


def hot_season(df, years):
    return df[df.index.month.isin([3, 4, 5]) & df.index.year.isin(years)]


# --- NAIA hot-season daily heat index 2011-2025 (tests 1 & 2) ---
naia_hi = station_daily_hi("98429_naia_pasay")
hs = hot_season(naia_hi, range(2011, 2026)).reset_index(names="date")
assert len(hs) == 15 * 92, len(hs)
hs[["date", "max_hi", "max_temp"]].round(2).to_csv(CLEAN / "naia_hotseason_hi.csv", index=False)

# --- 5 stations, Mar-May 2024 daily max HI (tests 4 & 6) ---
rows = {}
for key, label in STATIONS.items():
    s = hot_season(naia_hi if key.startswith("98429") else station_daily_hi(key), [2024]).max_hi
    assert len(s) == 92, (key, len(s))
    rows[label] = s.round(2).to_numpy()
idx = pd.date_range("2024-03-01", "2024-05-31")
pd.DataFrame(rows, index=idx).rename_axis("date").reset_index().to_csv(
    CLEAN / "stations_2024_hotseason_hi.csv", index=False)

# --- NAIA daily (station) 1991-2025 (tests 3, 7, 8) ---
nd = pd.read_csv(RAW / "stations" / "daily_98429_naia_pasay.csv.gz", names=DAILY_COLS,
                 parse_dates=["date"])
nd = nd[nd.date.dt.year.between(1991, 2025)][["date", "tavg", "tmin", "tmax"]]
nd.to_csv(CLEAN / "naia_daily.csv", index=False)

# --- 15 cities annual mean temperature 1991-2024, ERA5 (test 5) ---
ann = {}
for f in sorted(RAW.glob("daily_*.csv")):
    d = pd.read_csv(f, parse_dates=["date"])
    ann[d.city[0]] = d.groupby(d.date.dt.year).temperature_2m_mean.mean().round(3)
order = ["Laoag", "Tuguegarao", "Baguio", "Dagupan", "Manila", "Legazpi", "Puerto Princesa",
         "Iloilo", "Cebu", "Tacloban", "Zamboanga", "Cagayan de Oro", "Butuan", "Davao",
         "General Santos"]
pd.DataFrame(ann)[order].rename_axis("year").to_csv(CLEAN / "cities_annual_mean_temp.csv")

# --- Monthly electricity demand (Ember) 2024 (test 7) ---
e = pd.read_csv(RAW / "power" / "ember_monthly_philippines.csv", parse_dates=["Date"])
dem = e[(e["Electricity source"] == "Demand") & (e.Date.dt.year == 2024)]
dem = dem[["Date", "Generation (TWh)"]].rename(columns={"Date": "month", "Generation (TWh)": "demand_twh"})
dem.to_csv(CLEAN / "ph_demand_2024.csv", index=False)
assert len(dem) == 12

print("clean tables written:", sorted(p.name for p in CLEAN.iterdir()))
