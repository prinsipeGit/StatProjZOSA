"""Build analysis.xlsx: data sheets + one formula-driven sheet per statistical test."""
import datetime as dt
import json
import pathlib

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference, ScatterChart, Series
from openpyxl.chart.trendline import Trendline
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "clean"
OUT = ROOT / "analysis.xlsx"
TEXT = json.loads((ROOT / "scripts" / "conclusions.json").read_text()) \
    if (ROOT / "scripts" / "conclusions.json").exists() else {}

FONT = "Arial"
F_BASE = Font(name=FONT, size=10)
F_INPUT = Font(name=FONT, size=10, color="0000FF")
F_LINK = Font(name=FONT, size=10, color="008000")
F_BOLD = Font(name=FONT, size=10, bold=True)
F_TITLE = Font(name=FONT, size=15, bold=True, color="7A1F00")
F_SUB = Font(name=FONT, size=11, bold=True, color="FFFFFF")
F_NOTE = Font(name=FONT, size=9, italic=True, color="595959")
FILL_HEAD = PatternFill("solid", fgColor="B5451B")
FILL_SEC = PatternFill("solid", fgColor="F4D6C6")
FILL_KEY = PatternFill("solid", fgColor="FFF2CC")
FILL_IN = PatternFill("solid", fgColor="FFFF00")
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")

wb = Workbook()
wb.remove(wb.active)


# ---------------------------------------------------------------- helpers
def sheet(name, widths):
    ws = wb.create_sheet(name)
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.sheet_view.showGridLines = False
    return ws


class Sec:
    """Writes label / value / note rows down a test sheet and remembers addresses."""

    def __init__(self, ws, row=1):
        self.ws, self.r, self.at = ws, row, {}

    def title(self, text, sub):
        self.ws.cell(self.r, 1, text).font = F_TITLE
        self.r += 1
        c = self.ws.cell(self.r, 1, sub)
        c.font = F_NOTE
        self.r += 2

    def head(self, text, span=4):
        for col in range(1, span + 1):
            self.ws.cell(self.r, col).fill = FILL_HEAD
        self.ws.cell(self.r, 1, text).font = F_SUB
        self.r += 1

    def para(self, label, text, span=4, height=None):
        self.ws.cell(self.r, 1, label).font = F_BOLD
        self.ws.cell(self.r, 1).alignment = WRAP
        c = self.ws.cell(self.r, 2, text)
        c.font = F_BASE
        c.alignment = WRAP
        self.ws.merge_cells(start_row=self.r, start_column=2, end_row=self.r, end_column=span)
        if height:
            self.ws.row_dimensions[self.r].height = height
        self.r += 1

    def kv(self, key, label, value, fmt="0.0000", note="", kind="calc", key_result=False):
        ws = self.ws
        ws.cell(self.r, 1, label).font = F_BASE
        c = ws.cell(self.r, 2, value)
        c.font = {"input": F_INPUT, "link": F_LINK}.get(kind, F_BASE)
        c.number_format = fmt
        c.border = BOX
        if kind == "input":
            c.fill = FILL_IN
        if key_result:
            c.fill = FILL_KEY
            c.font = Font(name=FONT, size=10, bold=True, color=c.font.color.rgb if c.font.color else None)
        if note:
            n = ws.cell(self.r, 3, note)
            n.font = F_NOTE
            n.alignment = Alignment(vertical="top")
        self.at[key] = f"$B${self.r}"
        self.r += 1
        return self.at[key]

    def gap(self, n=1):
        self.r += n

    def conclusion(self, tid, span=4):
        t = TEXT.get(tid, {})
        self.head("Conclusion & recommendation", span)
        self.para("Conclusion", t.get("conclusion", "(to be written)"), span, height=t.get("h1", 75))
        self.para("Recommendation", t.get("recommendation", "(to be written)"), span, height=t.get("h2", 90))


def table_header(ws, row, col, headers):
    for j, h in enumerate(headers):
        c = ws.cell(row, col + j, h)
        c.font = Font(name=FONT, size=10, bold=True)
        c.fill = FILL_SEC
        c.border = BOX
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def cellw(ws, row, col, value, fmt=None, font=F_BASE, border=True):
    c = ws.cell(row, col, value)
    c.font = font
    if fmt:
        c.number_format = fmt
    if border:
        c.border = BOX
    return c


def finish_chart(ch, title, xt=None, yt=None, legend=True, w=17, h=8.5):
    ch.title = title
    ch.roundedCorners = False
    ch.width, ch.height = w, h
    if xt:
        ch.x_axis.title = xt
    if yt:
        ch.y_axis.title = yt
    if hasattr(ch, "x_axis"):
        ch.x_axis.delete = False
        ch.y_axis.delete = False
    if legend:
        ch.legend.position = "b"
        ch.legend.overlay = False
    else:
        ch.legend = None
    return ch


def decision(test_cell, crit_cell, two_sided_abs=True):
    t = f"ABS({test_cell})" if two_sided_abs else test_cell
    return f'=IF({t}>{crit_cell},"Reject H0","Fail to reject H0")'


# ---------------------------------------------------------------- data sheets
def data_sheet(name, df, fmts, widths, note):
    ws = sheet(name, widths)
    table_header(ws, 1, 1, list(df.columns))
    for i, row in enumerate(df.itertuples(index=False), start=2):
        for j, v in enumerate(row, start=1):
            if isinstance(v, str) and v.startswith("="):
                c = ws.cell(i, j, v)
                c.font = F_BASE
            else:
                c = ws.cell(i, j, None if pd.isna(v) else v)
                c.font = F_INPUT
            c.number_format = fmts[j - 1]
    ws.freeze_panes = "A2"
    nc = len(df.columns) + 2
    ws.cell(1, nc, "Notes").font = F_BOLD
    for k, line in enumerate(note.split("\n")):
        ws.cell(2 + k, nc, line).font = F_NOTE
    ws.column_dimensions[get_column_letter(nc)].width = 90
    return ws


hs = pd.read_csv(CLEAN / "naia_hotseason_hi.csv", parse_dates=["date"])
N_HS = len(hs)
hs_df = pd.DataFrame({
    "Date": hs.date.dt.date,
    "Year": [f"=YEAR(A{i})" for i in range(2, N_HS + 2)],
    "Max heat index (°C)": hs.max_hi.round(2),
    "Max temperature (°C)": hs.max_temp.round(1),
    "Danger day (HI ≥ 42 °C)": [f"=IF(C{i}>=Cover!$C$9,1,0)" for i in range(2, N_HS + 2)],
})
data_sheet("Data_NAIA_HotSeason", hs_df, ["yyyy-mm-dd", "0", "0.00", "0.0", "0"],
           [12, 7, 14, 14, 13],
           "PAGASA NAIA synoptic station (WMO 98429), Pasay City. Hot (dry) season = March-May, 2011-2025.\n"
           "Hourly temperature & relative humidity from NOAA Integrated Surface Database, via Meteostat bulk data "
           "(https://bulk.meteostat.net/v2/hourly/98429.csv.gz). Retrieved Dec 2026.\n"
           "Heat index per hour = NOAA Rothfusz regression (the formula PAGASA uses); "
           "daily value = maximum over the local day (UTC+8). Computed in scripts/prepare_data.py.\n"
           "Danger day = daily max heat index at or above PAGASA's 'Danger' threshold (Cover!C9 = 42 °C).")
HS = {c: f"Data_NAIA_HotSeason!${c}$2:${c}${N_HS + 1}" for c in "ABCDE"}

st = pd.read_csv(CLEAN / "stations_2024_hotseason_hi.csv", parse_dates=["date"])
STN = list(st.columns[1:])
st_df = st.copy()
st_df["date"] = st.date.dt.date
st_df = st_df.rename(columns={"date": "Date"})
data_sheet("Data_Stations2024", st_df, ["yyyy-mm-dd"] + ["0.00"] * 5, [12] + [15] * 5,
           "Daily maximum heat index (°C), 1 March - 31 May 2024, at five PAGASA synoptic stations:\n"
           "NAIA 98429, Tuguegarao 98233, Puerto Princesa 98618, Mactan 98646, Davao 98753.\n"
           "Source: NOAA ISD hourly observations via Meteostat; heat index computed as in Data_NAIA_HotSeason.")
for j in range(2, 7):
    wb["Data_Stations2024"].cell(1, j).alignment = Alignment(wrap_text=True, horizontal="center")
wb["Data_Stations2024"].row_dimensions[1].height = 30
ST = {name: f"Data_Stations2024!${get_column_letter(j)}$2:${get_column_letter(j)}$93"
      for j, name in enumerate(STN, start=2)}

nd = pd.read_csv(CLEAN / "naia_daily.csv", parse_dates=["date"])
N_ND = len(nd)
nd_df = pd.DataFrame({
    "Date": nd.date.dt.date,
    "Year": [f"=YEAR(A{i})" for i in range(2, N_ND + 2)],
    "Month": [f"=MONTH(A{i})" for i in range(2, N_ND + 2)],
    "Mean temp (°C)": nd.tavg, "Min temp (°C)": nd.tmin, "Max temp (°C)": nd.tmax,
})
data_sheet("Data_NAIA_Daily", nd_df, ["yyyy-mm-dd", "0", "0", "0.0", "0.0", "0.0"], [12, 7, 7, 12, 12, 12],
           "PAGASA NAIA synoptic station (WMO 98429) daily observations, 1991-2025.\n"
           "Source: NOAA Global Historical Climatology / ISD daily summaries via Meteostat "
           "(https://bulk.meteostat.net/v2/daily/98429.csv.gz). Retrieved Dec 2026.\n"
           "Some days before 2007 are missing in the archive; 2007-2025 are complete (>= 362 days/yr).")
ND = {c: f"Data_NAIA_Daily!${c}$2:${c}${N_ND + 1}" for c in "ABCDEF"}

ca = pd.read_csv(CLEAN / "cities_annual_mean_temp.csv")
CITIES = list(ca.columns[1:])
ca_df = ca.rename(columns={"year": "Year"})
data_sheet("Data_Cities_Annual", ca_df, ["0"] + ["0.00"] * len(CITIES), [7] + [11] * len(CITIES),
           "Annual mean of daily mean 2 m air temperature (°C), 1991-2024, for 15 Philippine cities.\n"
           "Source: Open-Meteo Historical Weather API (ERA5 reanalysis, ECMWF / Copernicus), "
           "https://open-meteo.com/en/docs/historical-weather-api . Retrieved Dec 2026.\n"
           "Annual means computed from daily values in scripts/prepare_data.py.")
for j in range(2, len(CITIES) + 2):
    wb["Data_Cities_Annual"].cell(1, j).alignment = Alignment(wrap_text=True, horizontal="center")
wb["Data_Cities_Annual"].row_dimensions[1].height = 30

dm = pd.read_csv(CLEAN / "ph_demand_2024.csv", parse_dates=["month"])
dm_df = pd.DataFrame({"Month": dm.month.dt.date, "Electricity demand (TWh)": dm.demand_twh})
data_sheet("Data_Demand2024", dm_df, ["mmm yyyy", "0.000"], [12, 16],
           "Philippines monthly electricity demand, 2024 (TWh).\n"
           "Source: Ember, Monthly Electricity Data (compiled from Department of Energy data), "
           "https://ember-energy.org/data/monthly-electricity-data/ . Retrieved Dec 2026.")


# ---------------------------------------------------------------- cover
cv = sheet("Cover", [3, 34, 22, 60])
wb.move_sheet("Cover", offset=-wb.index(cv))
cv.cell(1, 2, "Too Hot to Handle?").font = Font(name=FONT, size=22, bold=True, color="7A1F00")
cv.cell(2, 2, "A Statistical Analysis of Rising Heat in the Philippines and Its Policy Implications").font = \
    Font(name=FONT, size=12, italic=True)
cv.cell(3, 2, "Statistics Final Project - Computations Workbook").font = F_NOTE
cv.cell(5, 2, "Global settings").font = F_BOLD
for r, (lab, val, fmt, note) in enumerate([
    ("Significance level (α)", 0.05, "0.00", "Used by every test sheet. Change here to re-run all tests."),
    ("Confidence level", "=1-C6", "0%", ""),
    ("PAGASA heat index classes (°C)", "27-32 Caution · 33-41 Extreme caution · 42-51 Danger · ≥52 Extreme danger",
     "@", ""),
    ("'Danger' threshold (°C)", 42, "0", "PAGASA heat index classification"),
], start=6):
    cv.cell(r, 2, lab).font = F_BASE
    c = cv.cell(r, 3, val)
    c.number_format = fmt
    c.border = BOX
    c.font = F_INPUT if not str(val).startswith("=") else F_BASE
    if r in (6, 9):
        c.fill = FILL_IN
    cv.cell(r, 4, note).font = F_NOTE
ALPHA = "Cover!$C$6"

cv.cell(11, 2, "Group members").font = F_BOLD
cv.cell(11, 4, "Yellow cells = fill in. Blue text = raw input data. Black = formulas. Green = links.").font = F_NOTE
for k in range(6):
    c = cv.cell(12 + k, 2, f"Member {k + 1}:")
    c.font = F_BASE
    m = cv.cell(12 + k, 3, "")
    m.fill = FILL_IN
    m.border = BOX
    cv.merge_cells(start_row=12 + k, start_column=3, end_row=12 + k, end_column=4)

COVER_INDEX_ROW = 20  # filled after test sheets exist


# ---------------------------------------------------------------- T1 one proportion
ws = sheet("T1_OneProportion", [44, 16, 62, 14])
s = Sec(ws)
s.title("Test 1 - One-proportion z-test",
        "Were 'Danger' heat-index days at NAIA (Metro Manila) more common in the 2024 hot season than the 2011-2020 norm?")
s.head("Problem")
s.para("Question", "Is the proportion of hot-season (March-May) days in 2024 with a maximum heat index of 42 °C or "
       "higher at NAIA different from the 2011-2020 baseline proportion?", height=30)
s.para("Hypotheses", "H0: p = p0  (2024 share of danger days equals the 2011-2020 baseline)\n"
       "Ha: p ≠ p0  (two-tailed)", height=30)
s.head("Baseline proportion p0 (2011-2020)")
s.kv("x0", "Danger days, Mar-May 2011-2020",
     f'=SUMIFS({HS["E"]},{HS["B"]},">=2011",{HS["B"]},"<=2020")', "0", "SUMIFS over Data_NAIA_HotSeason")
s.kv("n0", "Days observed, Mar-May 2011-2020", f'=COUNTIFS({HS["B"]},">=2011",{HS["B"]},"<=2020")', "0")
p0 = s.kv("p0", "p0 = x0 / n0", f"={s.at['x0']}/{s.at['n0']}", "0.0000")
s.head("Sample: 2024 hot season")
x = s.kv("x", "x = danger days, Mar-May 2024", f'=SUMIFS({HS["E"]},{HS["B"]},2024)', "0")
n = s.kv("n", "n = days, Mar-May 2024", f'=COUNTIFS({HS["B"]},2024)', "0")
ph = s.kv("ph", "p̂ = x / n", f"={x}/{n}", "0.0000")
s.kv("chk", "Normal approx. check: n·p0 and n·(1-p0) ≥ 5",
     f'=IF(AND({n}*{p0}>=5,{n}*(1-{p0})>=5),"OK","Check")', "@")
s.head("Test statistic")
a = s.kv("alpha", "α", f"={ALPHA}", "0.00", "from Cover", kind="link")
z = s.kv("z", "z = (p̂ - p0) / √(p0·q0 / n)", f"=({ph}-{p0})/SQRT({p0}*(1-{p0})/{n})", "0.0000", key_result=True)
zc = s.kv("zc", "z critical (±)", f"=NORMSINV(1-{a}/2)", "0.0000")
s.kv("pv", "p-value (two-tailed)", f"=2*(1-NORMSDIST(ABS({z})))", "0.000000", key_result=True)
s.kv("dec", "Decision", decision(z, zc), "@", key_result=True)
s.head("95% confidence interval for p")
se = s.kv("se", "SE = √(p̂·q̂ / n)", f"=SQRT({ph}*(1-{ph})/{n})", "0.0000")
s.kv("lo", "Lower = p̂ - z·SE", f"={ph}-{zc}*{se}", "0.0000", key_result=True)
s.kv("hi", "Upper = p̂ + z·SE", f"={ph}+{zc}*{se}", "0.0000", key_result=True)
s.gap()
s.conclusion("T1")
T1 = s.at

# yearly table + chart (to the right)
r0 = 4
ws.cell(r0, 6, "Danger days per hot season, NAIA").font = F_BOLD
table_header(ws, r0 + 1, 6, ["Year", "Danger days", "Days", "Proportion"])
for k, yr in enumerate(range(2011, 2026)):
    rr = r0 + 2 + k
    cellw(ws, rr, 6, yr, "0")
    cellw(ws, rr, 7, f'=SUMIFS({HS["E"]},{HS["B"]},F{rr})', "0")
    cellw(ws, rr, 8, f'=COUNTIFS({HS["B"]},F{rr})', "0")
    cellw(ws, rr, 9, f"=G{rr}/H{rr}", "0.0%")
for col, w in zip("FGHI", [8, 12, 8, 11]):
    ws.column_dimensions[col].width = w
ch = BarChart()
ch.add_data(Reference(ws, min_col=7, min_row=r0 + 1, max_row=r0 + 16), titles_from_data=True)
ch.set_categories(Reference(ws, min_col=6, min_row=r0 + 2, max_row=r0 + 16))
finish_chart(ch, "Days with heat index ≥ 42 °C, March-May (NAIA)", "Year", "Days", legend=False)
ws.add_chart(ch, "K4")


# ---------------------------------------------------------------- T2 two proportions
ws = sheet("T2_TwoProportions", [44, 16, 62, 14])
s = Sec(ws)
s.title("Test 2 - Two-proportion z-test",
        "Are 'Danger' heat-index days more common in recent hot seasons (2021-2025) than a decade earlier (2011-2015)?")
s.head("Problem")
s.para("Question", "Is the proportion of March-May days with a maximum heat index ≥ 42 °C at NAIA in 2021-2025 "
       "different from the proportion in 2011-2015?", height=30)
s.para("Hypotheses", "H0: p1 - p2 = 0\nHa: p1 - p2 ≠ 0  (two-tailed)   [1 = 2021-2025, 2 = 2011-2015]", height=30)
s.head("Samples")
x1 = s.kv("x1", "x1 = danger days, 2021-2025",
          f'=SUMIFS({HS["E"]},{HS["B"]},">=2021",{HS["B"]},"<=2025")', "0")
n1 = s.kv("n1", "n1 = days, 2021-2025", f'=COUNTIFS({HS["B"]},">=2021",{HS["B"]},"<=2025")', "0")
p1 = s.kv("p1", "p̂1 = x1 / n1", f"={x1}/{n1}", "0.0000")
x2 = s.kv("x2", "x2 = danger days, 2011-2015",
          f'=SUMIFS({HS["E"]},{HS["B"]},">=2011",{HS["B"]},"<=2015")', "0")
n2 = s.kv("n2", "n2 = days, 2011-2015", f'=COUNTIFS({HS["B"]},">=2011",{HS["B"]},"<=2015")', "0")
p2 = s.kv("p2", "p̂2 = x2 / n2", f"={x2}/{n2}", "0.0000")
pp = s.kv("pp", "Pooled p̄ = (x1 + x2) / (n1 + n2)", f"=({x1}+{x2})/({n1}+{n2})", "0.0000")
s.head("Test statistic")
a = s.kv("alpha", "α", f"={ALPHA}", "0.00", "from Cover", kind="link")
z = s.kv("z", "z = (p̂1 - p̂2) / √(p̄q̄(1/n1 + 1/n2))",
         f"=({p1}-{p2})/SQRT({pp}*(1-{pp})*(1/{n1}+1/{n2}))", "0.0000", key_result=True)
zc = s.kv("zc", "z critical (±)", f"=NORMSINV(1-{a}/2)", "0.0000")
s.kv("pv", "p-value (two-tailed)", f"=2*(1-NORMSDIST(ABS({z})))", "0.000000", key_result=True)
s.kv("dec", "Decision", decision(z, zc), "@", key_result=True)
s.head("95% confidence interval for p1 - p2")
d = s.kv("d", "p̂1 - p̂2", f"={p1}-{p2}", "0.0000")
se = s.kv("se", "SE = √(p̂1q̂1/n1 + p̂2q̂2/n2)", f"=SQRT({p1}*(1-{p1})/{n1}+{p2}*(1-{p2})/{n2})", "0.0000")
s.kv("lo", "Lower", f"={d}-{zc}*{se}", "0.0000", key_result=True)
s.kv("hi", "Upper", f"={d}+{zc}*{se}", "0.0000", key_result=True)
s.gap()
s.conclusion("T2")
T2 = s.at
ws.cell(4, 6, "Share of danger days by period").font = F_BOLD
table_header(ws, 5, 6, ["Period", "Proportion"])
cellw(ws, 6, 6, "2011-2015")
cellw(ws, 6, 7, f"={p2}", "0.0%")
cellw(ws, 7, 6, "2021-2025")
cellw(ws, 7, 7, f"={p1}", "0.0%")
ws.column_dimensions["F"].width = 12
ws.column_dimensions["G"].width = 12
ch = BarChart()
ch.add_data(Reference(ws, min_col=7, min_row=5, max_row=7), titles_from_data=True)
ch.set_categories(Reference(ws, min_col=6, min_row=6, max_row=7))
finish_chart(ch, "Share of March-May days at 'Danger' heat index (NAIA)", None, "Proportion of days",
             legend=False, w=13)
ch.y_axis.number_format = "0%"
ws.add_chart(ch, "F10")


# ---------------------------------------------------------------- T3 one-sample t
ws = sheet("T3_OneSample_t", [44, 16, 62, 4, 12, 12, 12])
s = Sec(ws)
s.title("Test 3 - One-sample t-test",
        "Was NAIA's daily maximum temperature in April 2024 higher than its April climatological normal?")
s.head("Problem")
s.para("Question", "Does the mean daily maximum temperature at NAIA in April 2024 differ from the 1991-2020 "
       "April normal (μ0)?", height=30)
s.para("Hypotheses", "H0: μ = μ0\nHa: μ ≠ μ0  (two-tailed)", height=30)
s.head("Reference value μ0")
mu0 = s.kv("mu0", "μ0 = mean April Tmax, 1991-2020",
           f'=AVERAGEIFS({ND["F"]},{ND["B"]},">=1991",{ND["B"]},"<=2020",{ND["C"]},4)', "0.000",
           "AVERAGEIFS over Data_NAIA_Daily (all available April days)")
s.kv("mu0n", "April days used for μ0",
     f'=COUNTIFS({ND["B"]},">=1991",{ND["B"]},"<=2020",{ND["C"]},4,{ND["F"]},">-100")', "0")
s.head("Sample: April 2024 (table at right)")
RNG = "$F$6:$F$35"
n = s.kv("n", "n", f"=COUNT({RNG})", "0")
xb = s.kv("xbar", "x̄", f"=AVERAGE({RNG})", "0.000")
sd = s.kv("s", "s", f"=STDEV({RNG})", "0.000")
s.head("Test statistic")
a = s.kv("alpha", "α", f"={ALPHA}", "0.00", "from Cover", kind="link")
df_ = s.kv("df", "df = n - 1", f"={n}-1", "0")
se = s.kv("se", "SE = s / √n", f"={sd}/SQRT({n})", "0.0000")
t = s.kv("t", "t = (x̄ - μ0) / SE", f"=({xb}-{mu0})/{se}", "0.0000", key_result=True)
tc = s.kv("tc", "t critical (±)", f"=TINV({a},{df_})", "0.0000")
s.kv("pv", "p-value (two-tailed)", f"=TDIST(ABS({t}),{df_},2)", "0.0000E+00", key_result=True)
s.kv("dec", "Decision", decision(t, tc), "@", key_result=True)
s.head("95% confidence interval for μ")
s.kv("lo", "Lower = x̄ - t·SE", f"={xb}-{tc}*{se}", "0.000", key_result=True)
s.kv("hi", "Upper = x̄ + t·SE", f"={xb}+{tc}*{se}", "0.000", key_result=True)
s.gap()
s.conclusion("T3")
T3 = s.at
ws.cell(4, 5, "NAIA daily Tmax, April 2024").font = F_BOLD
table_header(ws, 5, 5, ["Date", "Tmax (°C)", "Normal μ0"])
for k in range(30):
    rr = 6 + k
    cellw(ws, rr, 5, dt.date(2024, 4, 1 + k), "mmm d")
    cellw(ws, rr, 6, f"=INDEX({ND['F']},MATCH(E{rr},{ND['A']},0))", "0.0", F_LINK)
    cellw(ws, rr, 7, f"={mu0}", "0.00")
ch = LineChart()
ch.add_data(Reference(ws, min_col=6, max_col=7, min_row=5, max_row=35), titles_from_data=True)
ch.set_categories(Reference(ws, min_col=5, min_row=6, max_row=35))
finish_chart(ch, "NAIA daily maximum temperature, April 2024 vs April normal", "Date", "°C")
ch.y_axis.scaling.min = 30
ws.add_chart(ch, "I4")


# ---------------------------------------------------------------- T4 independent t + F-test
ws = sheet("T4_Independent_t", [46, 16, 16, 50])
A_, B_ = STN[0], STN[3]  # NAIA vs Mactan
RA, RB = ST[A_], ST[B_]
s = Sec(ws)
s.title("Test 4 - Two independent samples t-test (with F-test for equality of variances)",
        "Was the 2024 hot-season heat index in Metro Manila (NAIA) different from Metro Cebu (Mactan)?")
s.head("Problem")
s.para("Question", "Is the mean daily maximum heat index from March to May 2024 at NAIA different from that at "
       "Mactan, Cebu?", height=30)
s.para("Hypotheses", "Variances:  H0: σ1² = σ2²   vs   Ha: σ1² ≠ σ2²\n"
       "Means:      H0: μ1 = μ2      vs   Ha: μ1 ≠ μ2   [1 = NAIA, 2 = Mactan]", height=30)
s.head("Samples (Data_Stations2024)")
n1 = s.kv("n1", "n1 (NAIA)", f"=COUNT({RA})", "0")
m1 = s.kv("m1", "x̄1 (NAIA)", f"=AVERAGE({RA})", "0.000")
v1 = s.kv("v1", "s1² (NAIA)", f"=VAR({RA})", "0.0000")
n2 = s.kv("n2", "n2 (Mactan)", f"=COUNT({RB})", "0")
m2 = s.kv("m2", "x̄2 (Mactan)", f"=AVERAGE({RB})", "0.000")
v2 = s.kv("v2", "s2² (Mactan)", f"=VAR({RB})", "0.0000")
a = s.kv("alpha", "α", f"={ALPHA}", "0.00", "from Cover", kind="link")
s.head("Step 1 - F-test for homogeneity of variance")
F = s.kv("F", "F = s1² / s2²", f"={v1}/{v2}", "0.0000", key_result=True)
s.kv("Fu", "Upper critical F(α/2; n1-1, n2-1)", f"=FINV({a}/2,{n1}-1,{n2}-1)", "0.0000")
s.kv("Fl", "Lower critical F = 1 / F(α/2; n2-1, n1-1)", f"=1/FINV({a}/2,{n2}-1,{n1}-1)", "0.0000")
Fp = s.kv("Fp", "p-value (two-tailed)",
          f"=2*MIN(FDIST({F},{n1}-1,{n2}-1),1-FDIST({F},{n1}-1,{n2}-1))", "0.0000", key_result=True)
eqv = s.kv("eqv", "Decision on variances",
           f'=IF({Fp}<{a},"Unequal variances (reject H0)","Equal variances (fail to reject H0)")', "@",
           key_result=True)
s.kv("ftest", "Check: Excel FTEST p-value", f"=FTEST({RA},{RB})", "0.0000")
s.head("Step 2a - Pooled-variance t-test (if variances equal)")
sp = s.kv("sp2", "sp² = ((n1-1)s1² + (n2-1)s2²)/(n1+n2-2)",
          f"=(({n1}-1)*{v1}+({n2}-1)*{v2})/({n1}+{n2}-2)", "0.0000")
sep = s.kv("sep", "SE = √(sp²(1/n1 + 1/n2))", f"=SQRT({sp}*(1/{n1}+1/{n2}))", "0.0000")
tp = s.kv("tp", "t", f"=({m1}-{m2})/{sep}", "0.0000")
dfp = s.kv("dfp", "df = n1 + n2 - 2", f"={n1}+{n2}-2", "0")
s.head("Step 2b - Welch t-test (if variances unequal)")
sew = s.kv("sew", "SE = √(s1²/n1 + s2²/n2)", f"=SQRT({v1}/{n1}+{v2}/{n2})", "0.0000")
tw = s.kv("tw", "t", f"=({m1}-{m2})/{sew}", "0.0000")
dfw = s.kv("dfw", "df (Welch-Satterthwaite)",
           f"=({v1}/{n1}+{v2}/{n2})^2/(({v1}/{n1})^2/({n1}-1)+({v2}/{n2})^2/({n2}-1))", "0.00")
s.head("Step 3 - Result (uses the test chosen in Step 1)")
use = f'LEFT({eqv},5)="Equal"'
s.kv("which", "Test used", f'=IF({use},"Pooled t-test","Welch t-test")', "@")
t = s.kv("t", "t", f"=IF({use},{tp},{tw})", "0.0000", key_result=True)
dff = s.kv("df", "df", f"=IF({use},{dfp},{dfw})", "0.00")
tc = s.kv("tc", "t critical (±)", f"=TINV({a},ROUND({dff},0))", "0.0000",
          "TINV needs whole df; Welch df rounded")
s.kv("pv", "p-value (two-tailed)", f"=TDIST(ABS({t}),ROUND({dff},0),2)", "0.0000E+00", key_result=True)
s.kv("dec", "Decision", decision(t, tc), "@", key_result=True)
s.kv("ttest", "Check: Excel TTEST p-value", f"=TTEST({RA},{RB},2,IF({use},2,3))", "0.0000E+00")
s.head("95% confidence interval for μ1 - μ2")
dd = s.kv("d", "x̄1 - x̄2", f"={m1}-{m2}", "0.000")
sef = f"IF({use},{sep},{sew})"
s.kv("lo", "Lower", f"={dd}-{tc}*{sef}", "0.000", key_result=True)
s.kv("hi", "Upper", f"={dd}+{tc}*{sef}", "0.000", key_result=True)
s.gap()
s.conclusion("T4")
T4 = s.at
ch = LineChart()
dsh = wb["Data_Stations2024"]
for col in (2, 5):
    ch.add_data(Reference(dsh, min_col=col, min_row=1, max_row=93), titles_from_data=True)
ch.set_categories(Reference(dsh, min_col=1, min_row=2, max_row=93))
finish_chart(ch, "Daily max heat index, Mar-May 2024: NAIA vs Mactan", "Date", "Heat index (°C)", w=20)
ch.x_axis.number_format = "mmm d"
ch.y_axis.scaling.min = 28
ws.add_chart(ch, "F4")


# ---------------------------------------------------------------- T5 paired t
ws = sheet("T5_Paired_t", [44, 16, 58, 4, 18, 13, 13, 12])
cs = wb["Data_Cities_Annual"]
s = Sec(ws)
s.title("Test 5 - Paired (related samples) t-test",
        "Are Philippine cities warmer in 2015-2024 than they were in 1991-2000?")
s.head("Problem")
s.para("Question", "For the same 15 cities, is the mean annual temperature in 2015-2024 different from 1991-2000? "
       "Each city is measured twice, so the samples are related.", height=30)
s.para("Hypotheses", "H0: μd = 0\nHa: μd ≠ 0  (two-tailed)   where d = (2015-2024 mean) - (1991-2000 mean)", height=30)
s.head("Differences (table at right)")
D = "$H$6:$H$20"
n = s.kv("n", "n (cities)", f"=COUNT({D})", "0")
db = s.kv("dbar", "d̄", f"=AVERAGE({D})", "0.0000")
sd = s.kv("sd", "sd", f"=STDEV({D})", "0.0000")
s.head("Test statistic")
a = s.kv("alpha", "α", f"={ALPHA}", "0.00", "from Cover", kind="link")
df_ = s.kv("df", "df = n - 1", f"={n}-1", "0")
se = s.kv("se", "SE = sd / √n", f"={sd}/SQRT({n})", "0.0000")
t = s.kv("t", "t = d̄ / SE", f"={db}/{se}", "0.0000", key_result=True)
tc = s.kv("tc", "t critical (±)", f"=TINV({a},{df_})", "0.0000")
s.kv("pv", "p-value (two-tailed)", f"=TDIST(ABS({t}),{df_},2)", "0.000000", key_result=True)
s.kv("dec", "Decision", decision(t, tc), "@", key_result=True)
s.kv("ttest", "Check: Excel TTEST p-value (paired)", "=TTEST($G$6:$G$20,$F$6:$F$20,2,1)", "0.000000")
s.head("95% confidence interval for μd")
s.kv("lo", "Lower = d̄ - t·SE", f"={db}-{tc}*{se}", "0.0000", key_result=True)
s.kv("hi", "Upper = d̄ + t·SE", f"={db}+{tc}*{se}", "0.0000", key_result=True)
s.gap()
s.conclusion("T5")
T5 = s.at
ws.cell(4, 5, "Decade mean temperature by city (°C)").font = F_BOLD
table_header(ws, 5, 5, ["City", "1991-2000", "2015-2024", "Difference d"])
ws.row_dimensions[5].height = 28
for k, city in enumerate(CITIES):
    rr = 6 + k
    colL = get_column_letter(2 + k)
    cellw(ws, rr, 5, city)
    cellw(ws, rr, 6, f"=AVERAGE(Data_Cities_Annual!{colL}2:{colL}11)", "0.00", F_LINK)
    cellw(ws, rr, 7, f"=AVERAGE(Data_Cities_Annual!{colL}26:{colL}35)", "0.00", F_LINK)
    cellw(ws, rr, 8, f"=G{rr}-F{rr}", "+0.00;-0.00")
ch = BarChart()
ch.add_data(Reference(ws, min_col=8, min_row=5, max_row=20), titles_from_data=True)
ch.set_categories(Reference(ws, min_col=5, min_row=6, max_row=20))
ch.type = "bar"
finish_chart(ch, "Warming per city: 2015-2024 minus 1991-2000 (°C)", None, "°C", legend=False, w=16, h=9)
ws.add_chart(ch, "J4")


# ---------------------------------------------------------------- T6 ANOVA + Tukey
ws = sheet("T6_ANOVA_Tukey", [40, 15, 15, 15, 15, 15, 15, 14])
s = Sec(ws)
s.title("Test 6 - One-way ANOVA (Completely Randomized Design) with Tukey HSD",
        "Did the 2024 hot-season heat index differ across five cities in Luzon, Palawan, Visayas and Mindanao?")
s.head("Problem", 8)
s.para("Question", "Is the mean daily maximum heat index (March-May 2024) the same at NAIA, Tuguegarao, "
       "Puerto Princesa, Mactan (Cebu) and Davao?", 8, height=30)
s.para("Hypotheses", "H0: μ1 = μ2 = μ3 = μ4 = μ5\nHa: at least one mean differs", 8, height=30)
s.head("Summary by station (Data_Stations2024)", 8)
hr = s.r
table_header(ws, hr, 1, ["Station", "n", "Sum", "Mean", "Variance", "(n-1)·s²", "n·(mean - grand)²"])
ALLR = "Data_Stations2024!$B$2:$F$93"
G_ROW0 = hr + 1
for k, name in enumerate(STN):
    rr = hr + 1 + k
    R = ST[name]
    cellw(ws, rr, 1, name)
    cellw(ws, rr, 2, f"=COUNT({R})", "0")
    cellw(ws, rr, 3, f"=SUM({R})", "#,##0.00")
    cellw(ws, rr, 4, f"=AVERAGE({R})", "0.000")
    cellw(ws, rr, 5, f"=VAR({R})", "0.0000")
    cellw(ws, rr, 6, f"=(B{rr}-1)*E{rr}", "#,##0.000")
    cellw(ws, rr, 7, f"=B{rr}*(D{rr}-$B${hr + 7})^2", "#,##0.000")
s.r = hr + 6
a = s.kv("alpha", "α", f"={ALPHA}", "0.00", "from Cover", kind="link")
gm = s.kv("grand", "Grand mean", f"=AVERAGE({ALLR})", "0.000")
k_ = s.kv("k", "k (groups)", f"=COUNT(B{G_ROW0}:B{G_ROW0 + 4})", "0")
N = s.kv("N", "N (all observations)", f"=SUM(B{G_ROW0}:B{G_ROW0 + 4})", "0")
s.gap()
s.head("ANOVA table", 8)
ar = s.r
table_header(ws, ar, 1, ["Source of variation", "SS", "df", "MS", "F", "p-value", "F critical"])
cellw(ws, ar + 1, 1, "Between groups")
cellw(ws, ar + 1, 2, f"=SUM(G{G_ROW0}:G{G_ROW0 + 4})", "#,##0.000")
cellw(ws, ar + 1, 3, f"={k_}-1", "0")
cellw(ws, ar + 1, 4, f"=B{ar + 1}/C{ar + 1}", "#,##0.000")
cellw(ws, ar + 1, 5, f"=D{ar + 1}/D{ar + 2}", "0.000").fill = FILL_KEY
cellw(ws, ar + 1, 6, f"=FDIST(E{ar + 1},C{ar + 1},C{ar + 2})", "0.00E+00").fill = FILL_KEY
cellw(ws, ar + 1, 7, f"=FINV({a},C{ar + 1},C{ar + 2})", "0.0000")
cellw(ws, ar + 2, 1, "Within groups (error)")
cellw(ws, ar + 2, 2, f"=SUM(F{G_ROW0}:F{G_ROW0 + 4})", "#,##0.000")
cellw(ws, ar + 2, 3, f"={N}-{k_}", "0")
cellw(ws, ar + 2, 4, f"=B{ar + 2}/C{ar + 2}", "#,##0.000")
cellw(ws, ar + 3, 1, "Total")
cellw(ws, ar + 3, 2, f"=B{ar + 1}+B{ar + 2}", "#,##0.000")
cellw(ws, ar + 3, 3, f"={N}-1", "0")
cellw(ws, ar + 3, 4, f"=DEVSQ({ALLR})", "#,##0.000")
ws.cell(ar + 3, 5, "← check: DEVSQ of all data = SS total").font = F_NOTE
s.r = ar + 5
s.at["F"] = f"$E${ar + 1}"
s.at["pv"] = f"$F${ar + 1}"
s.kv("dec", "Decision", f'=IF(E{ar + 1}>G{ar + 1},"Reject H0","Fail to reject H0")', "@", key_result=True)
s.gap()
s.head("Tukey HSD multiple comparison", 8)
q = s.kv("q", "q critical (studentized range), α = .05, k = 5, df = 455", 3.8732, "0.0000",
         "Studentized range table value (computed with scipy.stats.studentized_range.ppf(0.95, 5, 455)); "
         "table value for df = ∞ is 3.858", kind="input")
ws[q.replace("$", "")].comment = Comment("Excel has no studentized-range function, so this critical value "
                                         "is entered from a table / scipy.", "analysis")
nn = s.kv("nn", "n per group", f"=B{G_ROW0}", "0")
hsd = s.kv("hsd", "HSD = q·√(MSW / n)", f"={q}*SQRT(D{ar + 2}/{nn})", "0.0000", key_result=True)
tr = s.r
table_header(ws, tr, 1, ["Comparison", "Mean i", "Mean j", "Difference", "|Difference|", "Significant?",
                         "CI lower", "CI upper"])
pairs = [(i, j) for i in range(5) for j in range(i + 1, 5)]
short = ["NAIA", "Tuguegarao", "Puerto Princesa", "Mactan", "Davao"]
for p_, (i, j) in enumerate(pairs):
    rr = tr + 1 + p_
    cellw(ws, rr, 1, f"{short[i]} - {short[j]}")
    cellw(ws, rr, 2, f"=D{G_ROW0 + i}", "0.000")
    cellw(ws, rr, 3, f"=D{G_ROW0 + j}", "0.000")
    cellw(ws, rr, 4, f"=B{rr}-C{rr}", "+0.000;-0.000")
    cellw(ws, rr, 5, f"=ABS(D{rr})", "0.000")
    cellw(ws, rr, 6, f'=IF(E{rr}>{hsd},"Yes","No")', "@")
    cellw(ws, rr, 7, f"=D{rr}-{hsd}", "0.000")
    cellw(ws, rr, 8, f"=D{rr}+{hsd}", "0.000")
s.r = tr + 12
s.conclusion("T6", 8)
T6 = s.at
T6["tukey_rows"] = (tr + 1, tr + 10)
ch = BarChart()
ch.add_data(Reference(ws, min_col=4, min_row=hr, max_row=hr + 5), titles_from_data=True)
ch.set_categories(Reference(ws, min_col=1, min_row=hr + 1, max_row=hr + 5))
finish_chart(ch, "Mean daily max heat index, Mar-May 2024", None, "Heat index (°C)", legend=False, w=16)
ch.y_axis.scaling.min = 30
ws.add_chart(ch, "J4")


# ---------------------------------------------------------------- T7 correlation
ws = sheet("T7_Correlation", [44, 16, 56, 4, 11, 12, 9, 13, 14])
s = Sec(ws)
s.title("Test 7 - Pearson correlation, test of significance and confidence interval",
        "Does Philippine electricity demand rise with temperature? (monthly, 2024)")
s.head("Problem")
s.para("Question", "Is there a significant linear correlation between NAIA's monthly mean temperature (x) and "
       "the Philippines' average daily electricity demand (y) in 2024?", height=30)
s.para("Hypotheses", "H0: ρ = 0\nHa: ρ ≠ 0  (two-tailed)", height=30)
s.head("Sums (table at right: x = col F, y = col I)")
X, Y = "$F$6:$F$17", "$I$6:$I$17"
n = s.kv("n", "n (months)", f"=COUNT({X})", "0")
s.kv("sx", "Σx", f"=SUM({X})", "#,##0.000")
s.kv("sy", "Σy", f"=SUM({Y})", "#,##0.000")
s.kv("sxy", "Σxy", f"=SUMPRODUCT({X},{Y})", "#,##0.000")
s.kv("sx2", "Σx²", f"=SUMSQ({X})", "#,##0.000")
s.kv("sy2", "Σy²", f"=SUMSQ({Y})", "#,##0.000")
A_ = s.at
r = s.kv("r", "r = [nΣxy - ΣxΣy] / √([nΣx² - (Σx)²][nΣy² - (Σy)²])",
         f"=({n}*{A_['sxy']}-{A_['sx']}*{A_['sy']})/SQRT(({n}*{A_['sx2']}-{A_['sx']}^2)*({n}*{A_['sy2']}-{A_['sy']}^2))",
         "0.0000", key_result=True)
s.kv("rchk", "Check: CORREL", f"=CORREL({X},{Y})", "0.0000")
s.kv("r2", "r² (coefficient of determination)", f"={r}^2", "0.0000")
s.head("Test of significance")
a = s.kv("alpha", "α", f"={ALPHA}", "0.00", "from Cover", kind="link")
df_ = s.kv("df", "df = n - 2", f"={n}-2", "0")
t = s.kv("t", "t = r·√((n-2)/(1-r²))", f"={r}*SQRT({df_}/(1-{r}^2))", "0.0000", key_result=True)
tc = s.kv("tc", "t critical (±)", f"=TINV({a},{df_})", "0.0000")
s.kv("pv", "p-value (two-tailed)", f"=TDIST(ABS({t}),{df_},2)", "0.000000", key_result=True)
s.kv("dec", "Decision", decision(t, tc), "@", key_result=True)
s.head("95% confidence interval for ρ (Fisher z transformation)")
zr = s.kv("zr", "z' = FISHER(r) = ½ ln((1+r)/(1-r))", f"=FISHER({r})", "0.0000")
sez = s.kv("sez", "SE = 1 / √(n - 3)", f"=1/SQRT({n}-3)", "0.0000")
zc = s.kv("zc", "z critical", f"=NORMSINV(1-{a}/2)", "0.0000")
s.kv("lo", "Lower ρ = FISHERINV(z' - z·SE)", f"=FISHERINV({zr}-{zc}*{sez})", "0.0000", key_result=True)
s.kv("hi", "Upper ρ = FISHERINV(z' + z·SE)", f"=FISHERINV({zr}+{zc}*{sez})", "0.0000", key_result=True)
s.gap()
s.conclusion("T7")
T7 = s.at
ws.cell(4, 5, "Monthly data, 2024").font = F_BOLD
table_header(ws, 5, 5, ["Month", "x = NAIA mean temp (°C)", "Days", "Demand (TWh)", "y = Demand (GWh/day)"])
ws.row_dimensions[5].height = 42
for k in range(12):
    rr = 6 + k
    cellw(ws, rr, 5, f"=Data_Demand2024!A{2 + k}", "mmm", F_LINK)
    cellw(ws, rr, 6, f'=AVERAGEIFS({ND["D"]},{ND["B"]},YEAR(E{rr}),{ND["C"]},MONTH(E{rr}))', "0.00", F_LINK)
    cellw(ws, rr, 7, f"=DAY(DATE(YEAR(E{rr}),MONTH(E{rr})+1,0))", "0")
    cellw(ws, rr, 8, f"=Data_Demand2024!B{2 + k}", "0.000", F_LINK)
    cellw(ws, rr, 9, f"=H{rr}/G{rr}*1000", "0.00")
ws.cell(18, 5, "Demand ÷ days removes the effect of month length (Feb has 29 days in 2024).").font = F_NOTE
ch = ScatterChart()
ser = Series(Reference(ws, min_col=9, min_row=6, max_row=17), Reference(ws, min_col=6, min_row=6, max_row=17),
             title="Months of 2024")
ser.marker.symbol = "circle"
ser.marker.size = 8
ser.graphicalProperties.line.noFill = True
ser.trendline = Trendline(trendlineType="linear", dispRSqr=True)
ch.series.append(ser)
finish_chart(ch, "Temperature vs electricity demand, 2024", "NAIA monthly mean temperature (°C)",
             "PH demand (GWh/day)", legend=False, w=16, h=9)
ch.x_axis.scaling.min = 27
ch.y_axis.scaling.min = 280
ws.add_chart(ch, "E21")


# ---------------------------------------------------------------- T8 regression
ws = sheet("T8_Regression", [48, 16, 56, 4, 9, 13, 9, 13, 12])
s = Sec(ws)
s.title("Test 8 - Simple linear regression with confidence and prediction intervals",
        "How fast is Metro Manila's daily maximum temperature rising, and what should we expect in 2030?")
s.head("Problem")
s.para("Question", "Using NAIA annual mean daily maximum temperature (y) for 2007-2025 against year (x): is the "
       "trend significant, and what is the expected/predicted value for a chosen year x0?", height=30)
s.para("Hypotheses", "H0: β1 = 0 (no linear trend)\nHa: β1 ≠ 0", height=30)
X, Y = "$E$6:$E$24", "$F$6:$F$24"
s.head("Sums of squares (table at right)")
n = s.kv("n", "n (years)", f"=COUNT({X})", "0")
xb = s.kv("xb", "x̄", f"=AVERAGE({X})", "0.0000")
yb = s.kv("yb", "ȳ", f"=AVERAGE({Y})", "0.0000")
sxx = s.kv("sxx", "Sxx = Σ(x - x̄)²", f"=DEVSQ({X})", "#,##0.0000")
syy = s.kv("syy", "Syy = Σ(y - ȳ)²", f"=DEVSQ({Y})", "#,##0.0000")
sxy = s.kv("sxy", "Sxy = Σ(x - x̄)(y - ȳ)", f"=SUMPRODUCT({X}-{xb},{Y}-{yb})", "#,##0.0000")
s.head("Fitted line  ŷ = b0 + b1·x")
b1 = s.kv("b1", "b1 = Sxy / Sxx  (°C per year)", f"={sxy}/{sxx}", "0.00000", key_result=True)
b0 = s.kv("b0", "b0 = ȳ - b1·x̄", f"={yb}-{b1}*{xb}", "0.0000", key_result=True)
s.kv("chk", "Check: SLOPE / INTERCEPT", f'=TEXT(SLOPE({Y},{X}),"0.00000")&"  /  "&TEXT(INTERCEPT({Y},{X}),"0.0000")',
     "@")
s.kv("dec10", "Warming rate per decade (°C)", f"={b1}*10", "0.000")
s.head("ANOVA for regression")
ssr = s.kv("ssr", "SSR = b1·Sxy", f"={b1}*{sxy}", "0.0000")
sse = s.kv("sse", "SSE = Syy - SSR", f"={syy}-{ssr}", "0.0000")
mse = s.kv("mse", "MSE = SSE / (n - 2)", f"={sse}/({n}-2)", "0.000000")
se_ = s.kv("s", "s = √MSE (standard error of estimate)", f"=SQRT({mse})", "0.0000")
s.kv("R2", "R² = SSR / Syy", f"={ssr}/{syy}", "0.0000", key_result=True)
s.kv("r", "r", f"=SIGN({b1})*SQRT({ssr}/{syy})", "0.0000")
Fv = s.kv("F", "F = MSR / MSE  (df 1, n-2)", f"={ssr}/{mse}", "0.0000", key_result=True)
s.kv("Fp", "Significance F (p-value)", f"=FDIST({Fv},1,{n}-2)", "0.000000", key_result=True)
s.head("t-test and CI for the slope β1")
a = s.kv("alpha", "α", f"={ALPHA}", "0.00", "from Cover", kind="link")
tc = s.kv("tc", "t critical (±), df = n - 2", f"=TINV({a},{n}-2)", "0.0000")
seb1 = s.kv("seb1", "SE(b1) = s / √Sxx", f"={se_}/SQRT({sxx})", "0.000000")
tb1 = s.kv("tb1", "t = b1 / SE(b1)", f"={b1}/{seb1}", "0.0000", key_result=True)
s.kv("pb1", "p-value (two-tailed)", f"=TDIST(ABS({tb1}),{n}-2,2)", "0.000000", key_result=True)
s.kv("dec", "Decision", decision(tb1, tc), "@", key_result=True)
s.kv("b1lo", "β1 CI lower", f"={b1}-{tc}*{seb1}", "0.00000")
s.kv("b1hi", "β1 CI upper", f"={b1}+{tc}*{seb1}", "0.00000")
s.head("CI for the intercept β0")
seb0 = s.kv("seb0", "SE(b0) = s·√(1/n + x̄²/Sxx)", f"={se_}*SQRT(1/{n}+{xb}^2/{sxx})", "0.0000")
s.kv("tb0", "t = b0 / SE(b0)", f"={b0}/{seb0}", "0.0000")
s.kv("b0lo", "β0 CI lower", f"={b0}-{tc}*{seb0}", "0.0000")
s.kv("b0hi", "β0 CI upper", f"={b0}+{tc}*{seb0}", "0.0000")
s.head("Estimation and prediction at x0")
x0 = s.kv("x0", "x0 (year to estimate) - edit me", 2030, "0", kind="input")
yh = s.kv("yh", "ŷ0 = b0 + b1·x0", f"={b0}+{b1}*{x0}", "0.000", key_result=True)
sem = s.kv("sem", "SE(mean) = s·√(1/n + (x0-x̄)²/Sxx)", f"={se_}*SQRT(1/{n}+({x0}-{xb})^2/{sxx})", "0.0000")
s.kv("cilo", "95% CI for E(y | x0): lower", f"={yh}-{tc}*{sem}", "0.000", key_result=True)
s.kv("cihi", "95% CI for E(y | x0): upper", f"={yh}+{tc}*{sem}", "0.000", key_result=True)
sep = s.kv("sepr", "SE(pred) = s·√(1 + 1/n + (x0-x̄)²/Sxx)",
           f"={se_}*SQRT(1+1/{n}+({x0}-{xb})^2/{sxx})", "0.0000")
s.kv("pilo", "95% prediction interval for y0: lower", f"={yh}-{tc}*{sep}", "0.000", key_result=True)
s.kv("pihi", "95% prediction interval for y0: upper", f"={yh}+{tc}*{sep}", "0.000", key_result=True)
s.gap()
s.conclusion("T8")
T8 = s.at
ws.cell(4, 5, "NAIA annual mean of daily Tmax").font = F_BOLD
table_header(ws, 5, 5, ["x = Year", "y = Mean Tmax (°C)", "Days", "Fitted ŷ", "Residual"])
ws.row_dimensions[5].height = 30
for k, yr in enumerate(range(2007, 2026)):
    rr = 6 + k
    cellw(ws, rr, 5, yr, "0")
    cellw(ws, rr, 6, f'=AVERAGEIFS({ND["F"]},{ND["B"]},E{rr})', "0.000", F_LINK)
    cellw(ws, rr, 7, f'=COUNTIFS({ND["B"]},E{rr},{ND["F"]},">-100")', "0")
    cellw(ws, rr, 8, f"={b0}+{b1}*E{rr}", "0.000")
    cellw(ws, rr, 9, f"=F{rr}-H{rr}", "+0.000;-0.000")
ch = ScatterChart()
ser = Series(Reference(ws, min_col=6, min_row=6, max_row=24), Reference(ws, min_col=5, min_row=6, max_row=24),
             title="Annual mean Tmax")
ser.marker.symbol = "circle"
ser.marker.size = 7
ser.graphicalProperties.line.noFill = True
ser.trendline = Trendline(trendlineType="linear", dispRSqr=True, dispEq=True, forward=5)
ch.series.append(ser)
finish_chart(ch, "NAIA annual mean daily maximum temperature, 2007-2025 (trend to 2030)", "Year", "°C",
             legend=False, w=18, h=9)
ch.x_axis.scaling.min = 2005
ch.x_axis.scaling.max = 2031
ch.y_axis.scaling.min = 31
ws.add_chart(ch, "E27")


# ---------------------------------------------------------------- cover index
order = ["Cover", "T1_OneProportion", "T2_TwoProportions", "T3_OneSample_t", "T4_Independent_t", "T5_Paired_t",
         "T6_ANOVA_Tukey", "T7_Correlation", "T8_Regression", "Data_NAIA_HotSeason", "Data_Stations2024",
         "Data_NAIA_Daily", "Data_Cities_Annual", "Data_Demand2024"]
wb._sheets = [wb[nm] for nm in order]
r = COVER_INDEX_ROW
cv.cell(r, 2, "Summary of tests").font = F_BOLD
table_header(cv, r + 1, 2, ["Test (click to open)", "Statistic / p-value", "Decision"])
rows = [
    ("T1_OneProportion", "1. One proportion: danger days 2024 vs 2011-2020", T1, "z"),
    ("T2_TwoProportions", "2. Two proportions: 2021-25 vs 2011-15", T2, "z"),
    ("T3_OneSample_t", "3. One-sample t: April 2024 Tmax vs normal", T3, "t"),
    ("T4_Independent_t", "4. Independent t: NAIA vs Mactan heat index", T4, "t"),
    ("T5_Paired_t", "5. Paired t: 15 cities, 1991-2000 vs 2015-2024", T5, "t"),
    ("T6_ANOVA_Tukey", "6. ANOVA + Tukey: 5 stations heat index", T6, "F"),
    ("T7_Correlation", "7. Correlation: temperature vs electricity demand", T7, "t"),
    ("T8_Regression", "8. Regression: year → NAIA Tmax; 2030 forecast", T8, "tb1"),
]
for k, (sh, label, at, stat) in enumerate(rows):
    rr = r + 2 + k
    c = cellw(cv, rr, 2, label)
    c.hyperlink = f"#'{sh}'!A1"
    c.font = Font(name=FONT, size=10, color="0563C1", underline="single")
    pkey = "pb1" if sh == "T8_Regression" else "pv"
    cellw(cv, rr, 3, f'=TEXT({sh}!{at[stat]},"0.000")&"  /  p = "&TEXT({sh}!{at[pkey]},"0.0000")', "@", F_LINK)
    cellw(cv, rr, 4, f"={sh}!{at['dec']}", "@", F_LINK)
cv.cell(r + 11, 2, "Data sources").font = F_BOLD
for k, line in enumerate([
    "PAGASA synoptic stations (NAIA 98429, Tuguegarao 98233, Puerto Princesa 98618, Mactan 98646, Davao 98753): "
    "NOAA Integrated Surface Database via Meteostat (bulk.meteostat.net).",
    "15-city temperatures: Open-Meteo Historical Weather API, ERA5 reanalysis (ECMWF/Copernicus).",
    "Electricity demand: Ember Monthly Electricity Data (compiled from DOE).",
    "All data retrieved December 2026. Download & cleaning scripts: scripts/fetch_data.py, scripts/prepare_data.py.",
]):
    cv.cell(r + 12 + k, 2, line).font = F_NOTE

for w in wb.worksheets:
    w.sheet_properties.tabColor = "B5451B" if w.title.startswith("T") else (
        "7A1F00" if w.title == "Cover" else "A6A6A6")
    for row in w.iter_rows():
        for c in row:
            if c.value is not None and c.font.name != FONT:
                c.font = Font(name=FONT, size=c.font.size, bold=c.font.bold, italic=c.font.italic,
                              color=c.font.color)
wb.active = 0
wb.save(OUT)

# export the cell map so the verifier knows where results live
cellmap = {k: v for k, v in {"T1": T1, "T2": T2, "T3": T3, "T4": T4, "T5": T5, "T6": T6, "T7": T7,
                             "T8": T8}.items()}
(ROOT / "scripts" / "cellmap.json").write_text(json.dumps(cellmap, indent=1, default=str))
print("saved", OUT)
