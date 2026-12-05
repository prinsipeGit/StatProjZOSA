"""Download live weather data for Philippine cities from the Open-Meteo
Historical Weather API (ERA5 reanalysis) and NOAA's Oceanic Nino Index.

Outputs (data/raw/):
  daily_<city>.csv      1991-01-01 .. 2024-12-31 daily Tmax, Tmean, Tmin, rain, RH
  hourly_manila.csv     1991-2024 hourly temperature + relative humidity (for heat index)
  hourly_<city>.csv     2024 hourly for ANOVA cities
  oni.txt               NOAA CPC Oceanic Nino Index
"""
import json
import subprocess
import pathlib
import time
import urllib.parse

import pandas as pd

OUT = pathlib.Path(__file__).resolve().parent.parent / "data" / "raw"
OUT.mkdir(parents=True, exist_ok=True)

CITIES = {
    "Laoag": (18.1978, 120.5936),
    "Tuguegarao": (17.6132, 121.7270),
    "Baguio": (16.4023, 120.5960),
    "Dagupan": (16.0433, 120.3333),
    "Manila": (14.5995, 120.9842),
    "Legazpi": (13.1391, 123.7438),
    "Puerto Princesa": (9.7392, 118.7353),
    "Iloilo": (10.7202, 122.5621),
    "Cebu": (10.3157, 123.8854),
    "Tacloban": (11.2433, 125.0048),
    "Zamboanga": (6.9214, 122.0790),
    "Cagayan de Oro": (8.4542, 124.6319),
    "Butuan": (8.9475, 125.5406),
    "Davao": (7.1907, 125.4553),
    "General Santos": (6.1164, 125.1716),
}
STATIONS = {  # WMO id -> PAGASA station
    "98429": "naia_pasay",
    "98223": "laoag",
    "98233": "tuguegarao",
    "98618": "puerto_princesa",
    "98646": "mactan_cebu",
    "98753": "davao",
}
ARCHIVE ="https://archive-api.open-meteo.com/v1/archive"


def get(params):
    url = ARCHIVE + "?" + urllib.parse.urlencode(params)
    for attempt in range(5):
        try:
            out = subprocess.run(["curl", "-sSf", "--max-time", "300", url],
                                 check=True, capture_output=True).stdout
            return json.loads(out)
        except Exception as e:  # rate limit / transient
            print("  retry", attempt, e)
            time.sleep(15 * (attempt + 1))
    raise RuntimeError(url)


def slug(name):
    return name.lower().replace(" ", "_")


def daily(name, lat, lon):
    f = OUT / f"daily_{slug(name)}.csv"
    if f.exists():
        return
    d = get({
        "latitude": lat, "longitude": lon,
        "start_date": "1991-01-01", "end_date": "2024-12-31",
        "daily": "temperature_2m_max,temperature_2m_mean,temperature_2m_min,"
                 "precipitation_sum,relative_humidity_2m_mean",
        "timezone": "Asia/Manila",
    })["daily"]
    df = pd.DataFrame(d).rename(columns={"time": "date"})
    df.insert(0, "city", name)
    df.to_csv(f, index=False)
    print("saved", f.name, len(df))


def hourly(name, lat, lon, start, end):
    f = OUT / f"hourly_{slug(name)}.csv"
    if f.exists():
        return
    d = get({
        "latitude": lat, "longitude": lon,
        "start_date": start, "end_date": end,
        "hourly": "temperature_2m,relative_humidity_2m",
        "timezone": "Asia/Manila",
    })["hourly"]
    df = pd.DataFrame(d)
    df.insert(0, "city", name)
    df.to_csv(f, index=False)
    print("saved", f.name, len(df))


if __name__ == "__main__":
    for n, (la, lo) in CITIES.items():
        daily(n, la, lo)
        time.sleep(2)
    hourly("Manila", *CITIES["Manila"], "1991-01-01", "2024-12-31")
    for n in ["Tuguegarao", "Cebu", "Davao"]:
        hourly(n, *CITIES[n], "2024-01-01", "2024-12-31")
        time.sleep(2)
    # PAGASA synoptic station observations (via NOAA ISD, packaged by Meteostat).
    # Hourly rows are in UTC: date,hour,temp,dwpt,rhum,prcp,snow,wdir,wspd,wpgt,pres,tsun,coco
    st = OUT / "stations"
    st.mkdir(exist_ok=True)
    for wmo, label in STATIONS.items():
        for kind in ["hourly", "daily"]:
            f = st / f"{kind}_{wmo}_{label}.csv.gz"
            if not f.exists():
                subprocess.run(["curl", "-sSf", "-o", str(f),
                                f"https://bulk.meteostat.net/v2/{kind}/{wmo}.csv.gz"], check=True)
                print("saved", f.name)
    # Ember monthly electricity data (sourced from DOE); keep Philippines rows only
    ember = OUT / "power" / "ember_monthly_philippines.csv"
    if not ember.exists():
        ember.parent.mkdir(exist_ok=True)
        tmp = ember.with_suffix(".all.csv")
        subprocess.run(["curl", "-sSfL", "-o", str(tmp),
                        "https://files.ember-energy.org/public-downloads/generation/outputs/"
                        "release_generation_monthly_global.csv"], check=True)
        g = pd.read_csv(tmp)
        g[g.Area == "Philippines"].to_csv(ember, index=False)
        tmp.unlink()
        print("saved", ember.name)
    oni = OUT / "oni.txt"
    if not oni.exists():
        subprocess.run(["curl", "-sSf", "-o", str(oni),
                        "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"],
                       check=True)
        print("saved oni.txt")
