# Notebook Format (all members, all tests)

One test = one notebook (or one Excel sheet). Everyone uses the same 10 sections, in the
same order, with the same headings, so any member can read and review any test.

Works for either tool:
- **R Notebook:** copy `notebook/TEMPLATE.Rmd` and fill it in.
- **Excel:** one sheet per test. Column A = label, column B = value/formula, column C = note.
  Use the section headings below as bold rows.

---

## File naming

| Tool | Name | Example |
|---|---|---|
| R | `notebook/T#_ShortName.Rmd` | `notebook/T1_OneProportion.Rmd` |
| Excel | sheet `T#_ShortName` in `group_analysis.xlsx` | `T1_OneProportion` |

Charts are saved to `notebook/figures/T#_chart.png`.

## Shared rules

- **α = 0.05**, **95% CI** everywhere. Set it once at the top, never type 0.05 again.
- Read data only from `data/clean/` with relative paths. Don't edit the CSVs by hand; if a
  filter is needed, do it in the notebook so it's visible.
- **Rounding (for display only, never round mid-calculation):**
  - test statistics (z, t, F, r): 4 decimals
  - p-values: 4 decimals, or `< 0.0001`
  - means, SDs, CIs: 2 decimals, with units (°C, GWh/day)
  - proportions: as % with 1 decimal (45.7%)
- Show the **formula** for every computed quantity, then the value. Compute it by hand first
  (the formula), then confirm with R's built-in function (`prop.test`, `t.test`, `aov`, ...).
- Decision wording is always exactly **"Reject H0"** or **"Fail to reject H0"**.
- Use the same symbols as the class notes: p̂, x̄, s, n, df, SE, μ₀, p₀, d̄, sₚ², MSE, r, b₀, b₁.

---

## The 10 sections

### 0. Header
Test number and name, question in one line, owner, date last edited.

### 1. Problem
The research question in plain words, and why it matters (one or two sentences).

### 2. Data
- Source file and which rows/columns are used (the filter, e.g. "2024 only, station = Manila")
- Sample size(s)
- Short descriptive summary: n, mean/proportion, SD, min, max

### 3. Hypotheses
- H0 and Ha in symbols **and** in words
- Tail: two-tailed / right / left
- α

### 4. Assumptions & conditions
What the test needs and whether it holds, e.g.
- proportions: n·p₀ ≥ 5 and n·(1−p₀) ≥ 5
- t-tests: normality (Shapiro–Wilk or QQ plot), independence
- two samples: equal variances (F-test / Levene) → pooled or Welch
- ANOVA: normality per group, equal variances (Levene / Bartlett)
- regression: linearity, residual plot

State the result: "OK" or "violated → what we did about it".

### 5. Test statistic
Step by step: SE, then the statistic, then df. Formula above each value.

### 6. Decision
- Critical value(s) and p-value
- Rule used ("|z| > z crit" or "p < α")
- **Reject H0 / Fail to reject H0**
- Built-in function output pasted below as a cross-check

### 7. Confidence interval
Formula, lower, upper, and one sentence on what it means.
(ANOVA: Tukey HSD pairwise intervals. Regression: CI for slope + prediction interval.)

### 8. Chart
One chart that shows the result (bar of proportions, boxplot of groups, scatter + fit line).
Title, axis labels with units, data source in caption.

### 9. Conclusion
Template: *"[Reject / Fail to reject] H0 ([stat] = …, p = …). [What the numbers show, with
units and the CI]. Therefore, [answer to the question in plain words]."*

### 10. Recommendation
Who should do what, based on this result (e.g. DENR, DA, DOE, PAGASA, LGUs, households).
Two to four sentences, tied to the actual finding.
