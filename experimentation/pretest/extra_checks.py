"""Two follow-ups to compare_methods.py: autocorrelation in the time series model, and the 2008 drop. No data after 2008.

Run from the repo root: PYTHONPATH=. uv run --group experimentation python experimentation/pretest/extra_checks.py
"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX
from compare_methods import *

g, _ = ts("RGGI"); r = g.loc[slice(*TR)]
print("time series residual autocorrelation, lags 1, 2, 12:", [round(r.autocorr(k), 2) for k in (1, 2, 12)])
Z = 100 * Y / Y.loc[slice(*TR)].mean(); idx = Z.index
E = pd.DataFrame({"trend": np.arange(len(idx)) / 12, **{k: C[k]["RGGI"].values for k in ("heating", "cooling", "unemp", "gas")}}, index=idx)
S = pd.get_dummies(idx.month, drop_first=True).astype(float).set_index(idx); S.columns = [f"m{c}" for c in S]
def arx(ex, order, seas=(0, 0, 0, 0)):
    tr, te = slice(*TR), slice(*TE); m = SARIMAX(Z["RGGI"].loc[tr], exog=ex.loc[tr], order=order, seasonal_order=seas, trend="c").fit(disp=0, maxiter=500)
    f = m.get_forecast(36, exog=ex.loc[te]); return Z["RGGI"].loc[te] - f.predicted_mean, m
for n, ex, o, s in (("same regression, AR(1) errors", E.join(S), (1, 0, 0), (0, 0, 0, 0)), ("same regression, AR(2) errors", E.join(S), (2, 0, 0), (0, 0, 0, 0)), ("SARIMAX (1,0,0)(1,0,0)12, 4 covariates + trend", E, (1, 0, 0), (1, 0, 0, 12))):
    q, m = arx(ex, o, s); print(f"{n:<50}", {k: round(float(v), 1) for k, v in score(q).items()}, "unemp", round(m.params["unemp"], 1), "se", round(m.bse["unemp"], 1))

u = units(); u["main"] = main_fuel(u, 2008); a = u[u.arp & (u.main != "oil") & u.state.isin(RGGI)]
t = a[a.year.isin([2006, 2007, 2008])].pivot_table(index=["state", "main"], columns="year", values="co2Mass", aggfunc="sum").fillna(0) / 1e6; t["chg"] = t[2008] - t[2007]
print("\nregion change 2007-08, M tons", round(t.chg.sum(), 1)); print(t[t.chg.abs() > .15].sort_values("chg").round(1).to_string())
f = a[a.year.isin([2007, 2008])].pivot_table(index=["state", "facilityName", "main"], columns="year", values="co2Mass", aggfunc="sum").fillna(0) / 1e6; f["chg"] = f[2008] - f[2007]; print(f.sort_values("chg").head(10).round(2).to_string())
gs = scm("RGGI")[0].loc["2007-01":"2008-12"]; print("SCM gap, rolling quarter:", {str(k): round(v, 1) for k, v in gs.groupby(gs.index.asfreq("Q")).mean().items()})
c = {k: C[k]["RGGI"].groupby(C[k].index.year).sum().loc[2006:2008].round(0).to_dict() for k in ("heating", "cooling")}; print("region degree days", c)

# Chart: actual vs both counterfactuals
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ink, ink2, act = "#191919", "#666666", Z["RGGI"]
L = [("Time series + covariates", act - ts("RGGI")[0], "#00b894"), ("Synthetic control", act - scm("RGGI")[0], "#f47230"), ("Actual RGGI states", act, "#257de0")]
fig, ax = plt.subplots(figsize=(9, 4.6), dpi=160); ends = []
for n, s, c in L:
    s = s.rolling(12).mean().dropna(); t = s.index.to_timestamp(); ax.plot(t, s, color=c, lw=2, label=n, solid_capstyle="round")
    ax.plot(t[-1], s.iloc[-1], "o", ms=8, color=c, mec="white", mew=2, clip_on=False); ends.append([n, s.iloc[-1], s.iloc[-1]])
ends.sort(key=lambda e: e[1])
for i in range(1, 3): ends[i][2] = max(ends[i][2], ends[i - 1][2] + 3.4)
for n, v, h in ends: ax.annotate(f"{n}\n{v:.0f}", (t[-1], h), xytext=(10, 0), textcoords="offset points", va="center", color=ink, fontsize=9)
ax.axvspan(pd.Timestamp("2006-01-01"), t[-1], color="#f4f4f4", lw=0, zorder=0); ax.set_xlim(t[0], t[-1]); ax.set_ylim(85, 125); ax.set_yticks(range(85, 126, 5))
ax.grid(axis="y", color="#e7e7e7", lw=1); ax.set_axisbelow(True); ax.tick_params(colors=ink2, length=0, labelsize=9)
for k, v in ax.spines.items(): v.set_visible(k == "bottom"); v.set_color("#c2c2c2")
ax.text(pd.Timestamp("2005-10-15"), 123.6, "Models fit on these years", color=ink2, fontsize=9, ha="right", va="center"); ax.text(pd.Timestamp("2006-02-15"), 123.6, "Prediction checked here", color=ink2, fontsize=9, va="center")
ax.legend(loc="lower left", frameon=False, fontsize=9, labelcolor=ink)
fig.text(.06, .95, "Both methods run low in 2006–07 and miss the 2008 downturn", fontsize=13, color=ink, weight="bold")
fig.text(.06, .905, "Non-oil power-plant CO2, 12-month average, 1998–2005 = 100. RGGI began January 2009.", fontsize=9.5, color=ink2)
fig.subplots_adjust(left=.06, right=.79, top=.87, bottom=.08); fig.savefig(__file__.replace("extra_checks.py", "method_comparison.png"))
big = f[f.index.get_level_values("facilityName").str.contains("Lovett|Russell")].chg.sum()
print("\nLovett + Russell change", round(big, 2), "M tons, share of region's drop", round(big / f.chg.sum(), 2))

# Time series without unemployment, then both methods with the two closed plants removed from every year
show = lambda n, g: print(f"{n:<48}", {k: round(float(v), 1) for k, v in score(g).items()})
no_u = ("heating", "cooling", "gas"); show("time series, no unemployment", ts("RGGI", no_u)[0]); print("  fit error", round(float(np.sqrt((ts("RGGI", no_u)[0].loc[slice(*TR)] ** 2).mean())), 1))
pl = pd.Series({s: score(ts(s, no_u)[0])["miss"] for s in D}); print("  donors: mean miss", round(pl.mean(), 1), "median", round(pl.median(), 1), "median size", round(pl.abs().median(), 1))
for st in ("1998-01", "2000-01", "2001-01"):
    for en in ("2004-12", "2005-12"): show(f"  fit {st} to {en}", ts("RGGI", no_u, tr=(st, en))[0])
c = a[a.facilityName.str.contains("Lovett|Russell") & a.year.between(1998, 2008)]; c = c.groupby(["year", "month"]).co2Mass.sum()
c.index = pd.PeriodIndex([f"{y}-{m:02d}" for y, m in c.index], freq="M"); Y["RGGI"] = Y["RGGI"] - c.reindex(Y.index).fillna(0)
show("SCM, without Lovett and Russell", scm("RGGI")[0]); show("time series main, without them", ts("RGGI")[0])
