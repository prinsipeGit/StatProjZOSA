"""Evaluate analysis.xlsx formulas with the `formulas` engine and compare to scipy results."""
import json
import pathlib
import sys

import formulas
import numpy as np
import pandas as pd
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "clean"
cm = json.loads((ROOT / "scripts" / "cellmap.json").read_text())
SHEETS = {"T1": "T1_ONEPROPORTION", "T2": "T2_TWOPROPORTIONS", "T3": "T3_ONESAMPLE_T", "T4": "T4_INDEPENDENT_T",
          "T5": "T5_PAIRED_T", "T6": "T6_ANOVA_TUKEY", "T7": "T7_CORRELATION", "T8": "T8_REGRESSION"}

xl = formulas.ExcelModel().loads(str(ROOT / "analysis.xlsx")).finish()
sol = xl.calculate()
vals = {}
errors = []
for k, v in sol.items():
    key = k.upper()
    try:
        x = v.value[0, 0] if hasattr(v, "value") else v
    except Exception:
        x = v
    vals[key] = x
    if isinstance(x, (formulas.tokens.operand.XlError,)) or (isinstance(x, str) and x.startswith("#")):
        errors.append((k, x))


def get(t, key):
    addr = cm[t][key].replace("$", "")
    for k, v in vals.items():
        if k.endswith(f"{SHEETS[t]}'!{addr}") or k.endswith(f"{SHEETS[t]}!{addr}"):
            return v
    raise KeyError((t, key, addr))


print("formula errors:", len(errors), errors[:10])

# ---- expected values (scipy) ----
hs = pd.read_csv(CLEAN / "naia_hotseason_hi.csv", parse_dates=["date"])
hs["danger"] = (hs.max_hi >= 42).astype(int)
yr = hs.date.dt.year
p0 = hs[yr.between(2011, 2020)].danger.mean()
s24 = hs[yr == 2024].danger
exp = {}
exp["T1"] = {"p0": p0, "ph": s24.mean(), "z": (s24.mean() - p0) / np.sqrt(p0 * (1 - p0) / len(s24))}
a, b = hs[yr.between(2021, 2025)].danger, hs[yr.between(2011, 2015)].danger
pp = (a.sum() + b.sum()) / (len(a) + len(b))
exp["T2"] = {"z": (a.mean() - b.mean()) / np.sqrt(pp * (1 - pp) * (1 / len(a) + 1 / len(b)))}
nd = pd.read_csv(CLEAN / "naia_daily.csv", parse_dates=["date"])
apr = nd[nd.date.dt.month == 4]
mu0 = apr[apr.date.dt.year.between(1991, 2020)].tmax.mean()
r3 = stats.ttest_1samp(apr[apr.date.dt.year == 2024].tmax, mu0)
exp["T3"] = {"mu0": mu0, "t": r3.statistic, "pv": r3.pvalue}
st = pd.read_csv(CLEAN / "stations_2024_hotseason_hi.csv")
A, B = st.iloc[:, 1], st.iloc[:, 4]
lev = stats.levene(A, B)
F = A.var() / B.var()
Fp = 2 * min(stats.f.sf(F, 91, 91), stats.f.cdf(F, 91, 91))
r4 = stats.ttest_ind(A, B, equal_var=Fp >= 0.05)
exp["T4"] = {"F": F, "Fp": Fp, "t": r4.statistic}
print(f"   (info) Levene p = {lev.pvalue:.4f}, F-test p = {Fp:.4f}")
ca = pd.read_csv(CLEAN / "cities_annual_mean_temp.csv", index_col=0)
d = ca.loc[2015:2024].mean() - ca.loc[1991:2000].mean()
r5 = stats.ttest_1samp(d, 0)
exp["T5"] = {"dbar": d.mean(), "t": r5.statistic, "pv": r5.pvalue}
r6 = stats.f_oneway(*[st[c] for c in st.columns[1:]])
exp["T6"] = {"F": r6.statistic, "pv": r6.pvalue}
dm = pd.read_csv(CLEAN / "ph_demand_2024.csv", parse_dates=["month"])
y7 = dm.demand_twh / dm.month.dt.days_in_month * 1000
x7 = [nd[(nd.date.dt.year == 2024) & (nd.date.dt.month == m)].tavg.mean() for m in range(1, 13)]
r7 = stats.pearsonr(x7, y7)
ci7 = r7.confidence_interval(0.95)
exp["T7"] = {"r": r7.statistic, "pv": r7.pvalue, "lo": ci7.low, "hi": ci7.high}
ann = nd[nd.date.dt.year.between(2007, 2025)].groupby(nd.date.dt.year).tmax.mean()
lr = stats.linregress(ann.index, ann.values)
exp["T8"] = {"b1": lr.slope, "b0": lr.intercept, "R2": lr.rvalue ** 2, "pb1": lr.pvalue,
             "yh": lr.intercept + lr.slope * 2030}

bad = 0
for t, e in exp.items():
    for k, v in e.items():
        w = float(get(t, k))
        ok = np.isclose(w, v, rtol=1e-6, atol=1e-9)
        bad += not ok
        print(f"{t}.{k:5s} workbook={w:.6g}  scipy={v:.6g}  {'OK' if ok else 'MISMATCH'}")
for t in exp:
    print(t, "decision:", get(t, "dec"))
summary = {t: {k: (float(get(t, k)) if not isinstance(get(t, k), str) else get(t, k))
               for k in cm[t] if not isinstance(cm[t][k], list)} for t in cm}
(ROOT / "scripts" / "results.json").write_text(json.dumps(summary, indent=1, default=str))
sys.exit(1 if bad or errors else 0)
