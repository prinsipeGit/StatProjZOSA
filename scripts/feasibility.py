"""Quick feasibility check: run every planned test on the downloaded data."""
import pathlib
import numpy as np
import pandas as pd
from scipy import stats

RAW = pathlib.Path(__file__).resolve().parent.parent / "data" / "raw"


def heat_index_c(t_c, rh):
    """NOAA/Rothfusz heat index (same formula PAGASA references), in deg C."""
    t = t_c * 9 / 5 + 32
    simple = 0.5 * (t + 61.0 + (t - 68.0) * 1.2 + rh * 0.094)
    hi = (-42.379 + 2.04901523 * t + 10.14333127 * rh - 0.22475541 * t * rh
          - 6.83783e-3 * t ** 2 - 5.481717e-2 * rh ** 2 + 1.22874e-3 * t ** 2 * rh
          + 8.5282e-4 * t * rh ** 2 - 1.99e-6 * t ** 2 * rh ** 2)
    adj1 = ((13 - rh) / 4) * np.sqrt(np.clip((17 - np.abs(t - 95)) / 17, 0, None))
    adj2 = ((rh - 85) / 10) * ((87 - t) / 5)
    hi = np.where((rh < 13) & (t >= 80) & (t <= 112), hi - adj1, hi)
    hi = np.where((rh > 85) & (t >= 80) & (t <= 87), hi + adj2, hi)
    hi = np.where((simple + t) / 2 < 80, simple, hi)
    return (hi - 32) * 5 / 9


def daily_max_hi(city):
    h = pd.read_csv(RAW / f"hourly_{city}.csv", parse_dates=["time"])
    h["hi"] = heat_index_c(h.temperature_2m, h.relative_humidity_2m)
    return h.groupby(h.time.dt.date)["hi"].max().rename("hi_max").pipe(
        lambda s: s.set_axis(pd.to_datetime(s.index)))


def daily(city):
    return pd.read_csv(RAW / f"daily_{city}.csv", parse_dates=["date"])


mnl_hi = daily_max_hi("manila")
dry = mnl_hi[mnl_hi.index.month.isin([3, 4, 5])]
danger = dry >= 42
base = danger[(danger.index.year >= 1991) & (danger.index.year <= 2020)].mean()
p24 = danger[danger.index.year == 2024]
p23 = danger[danger.index.year == 2023]
print(f"Manila Mar-May max HI: 2024 mean {dry[dry.index.year==2024].mean():.1f}, max {dry.max():.1f}")
print(f"[1] 1-prop: danger days 2024 {p24.sum()}/{len(p24)}={p24.mean():.3f} vs baseline {base:.3f}")
z = (p24.mean() - base) / np.sqrt(base * (1 - base) / len(p24))
print(f"    z={z:.2f}")
x1, x2, n1, n2 = p24.sum(), p23.sum(), len(p24), len(p23)
pp = (x1 + x2) / (n1 + n2)
z2 = (x1 / n1 - x2 / n2) / np.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2))
print(f"[2] 2-prop: 2024 {x1}/{n1} vs 2023 {x2}/{n2}, z={z2:.2f}")
for yr in range(2014, 2025):
    print("     ", yr, danger[danger.index.year == yr].sum())

m = daily("manila")
apr = m[m.date.dt.month == 4]
normal = apr[(apr.date.dt.year <= 2020)].temperature_2m_max.mean()
a24 = apr[apr.date.dt.year == 2024].temperature_2m_max
print(f"[3] 1-sample t: Apr 2024 Tmax mean {a24.mean():.2f} vs normal {normal:.2f}",
      stats.ttest_1samp(a24, normal))

c = daily("cebu")
c24 = c[(c.date.dt.year == 2024) & (c.date.dt.month == 4)].temperature_2m_max
print(f"[4] indep: Manila {a24.mean():.2f} (sd {a24.std():.2f}) vs Cebu {c24.mean():.2f} (sd {c24.std():.2f})")
print("    levene", stats.levene(a24, c24), "F", a24.var() / c24.var())
print("    t", stats.ttest_ind(a24, c24, equal_var=False))

rows = []
for f in sorted(RAW.glob("daily_*.csv")):
    d = pd.read_csv(f, parse_dates=["date"])
    y = d.date.dt.year
    rows.append((d.city[0], d[(y >= 1991) & (y <= 2000)].temperature_2m_mean.mean(),
                 d[(y >= 2015) & (y <= 2024)].temperature_2m_mean.mean()))
pr = pd.DataFrame(rows, columns=["city", "t9100", "t1524"])
print("[5] paired:", (pr.t1524 - pr.t9100).describe()[["mean", "std", "min"]].round(3).to_dict(),
      stats.ttest_rel(pr.t1524, pr.t9100))

groups = {}
for city in ["manila", "tuguegarao", "cebu", "davao"]:
    s = daily_max_hi(city)
    groups[city] = s[(s.index.year == 2024) & (s.index.month == 4)]
print("[6] ANOVA Apr 2024 max HI:", {k: round(v.mean(), 1) for k, v in groups.items()},
      stats.f_oneway(*groups.values()))

oni = pd.read_csv(RAW / "oni.txt", sep=r"\s+")
oni_yr = oni.groupby("YR").ANOM.mean()
ann = m.groupby(m.date.dt.year).temperature_2m_mean.mean()
j = pd.concat([oni_yr.rename("oni"), ann.rename("t")], axis=1).dropna()
j["oni_lag"] = oni_yr.shift(1)
for col in ["oni", "oni_lag"]:
    jj = j.dropna()
    print(f"[7] corr {col} vs Manila annual Tmean:", stats.pearsonr(jj[col], jj.t))
# detrended monthly version
m["ym"] = m.date.dt.to_period("M")
mon = m.groupby("ym").temperature_2m_mean.mean()
anom = mon - mon.groupby(mon.index.month).transform("mean")
oni["ym"] = [pd.Period(year=int(y), month=i % 12 + 1, freq="M") for i, y in enumerate(oni.YR)]
o = oni.set_index("ym").ANOM
for lag in [0, 2, 4, 6]:
    jj = pd.concat([o.shift(lag), anom], axis=1).dropna()
    print(f"    monthly lag {lag}:", round(stats.pearsonr(jj.iloc[:, 0], jj.iloc[:, 1])[0], 3), len(jj))

tmax_ann = m.groupby(m.date.dt.year).temperature_2m_max.mean()
lr = stats.linregress(tmax_ann.index, tmax_ann.values)
print(f"[8] regression Manila annual Tmax ~ year: slope {lr.slope:.4f}/yr, r={lr.rvalue:.3f}, p={lr.pvalue:.2g}, "
      f"2030 pred {lr.intercept + lr.slope * 2030:.2f}")
