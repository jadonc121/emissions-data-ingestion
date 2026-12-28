"""Chart and placebo detail for the RGGI result. Run: uv run --group experimentation python experimentation/rggi/rggi_chart.py (PYTHONPATH=.)"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd
from experimentation.rggi.rggi import *

res = run(main_sample(load_units())); g, region = res["gaps"], res["region"]
print("verdicts", res["verdict"])
base = 12 * region.loc[slice(*TRAIN)].mean() / 1e6; print("1997-2005 average, M tons a year:", round(base, 1))
for w in (PRIMARY, SECONDARY):
    m = g.loc[slice(*w)].mean(); big = m[m.abs() >= abs(m[REGION])].sort_values(); print(w, big.round(0).to_dict(), "| M tons a year", round(m[REGION] * base / 100, 1))
act = 100 * region / region.loc[slice(*TRAIN)].mean(); syn = act - g[REGION]
ink, ink2, blue, orange = "#191919", "#666666", "#257de0", "#f47230"
roll = lambda s: s.rolling(12).mean().dropna()
fig, axes = plt.subplots(2, 1, figsize=(9, 8), dpi=150, sharex=True); a, b = axes
for s, c, n in ((syn, orange, "Synthetic region"), (act, blue, "Actual RGGI states")):
    r = roll(s); t = r.index.to_timestamp(); a.plot(t, r, color=c, lw=2, label=n); a.plot(t[-1], r.iloc[-1], "o", ms=8, color=c, mec="white", mew=2, clip_on=False)
    a.annotate(f"{n}\n{r.iloc[-1]:.0f}", (t[-1], r.iloc[-1]), xytext=(10, 0), textcoords="offset points", va="center", fontsize=9, color=ink)
for s in g.columns[1:]: r = roll(g[s]); b.plot(r.index.to_timestamp(), r, color="#c9c9c9", lw=.9, label="31 donor states (no policy)" if s == g.columns[1] else None)
r = roll(g[REGION]); b.plot(t, r, color=blue, lw=2.4, label="RGGI states"); b.plot(t[-1], r.iloc[-1], "o", ms=8, color=blue, mec="white", mew=2, clip_on=False)
b.annotate(f"RGGI states\n{r.iloc[-1]:.0f}".replace("-", "\u2212"), (t[-1], r.iloc[-1]), xytext=(10, 0), textcoords="offset points", va="center", fontsize=9, color=ink)
a.set_ylim(40, 125); b.set_ylim(-80, 80); b.axhline(0, color="#8a8a8a", lw=1)
clip = [s for s in g.columns[1:] if roll(g[s]).abs().max() > 80]; print("donors leaving the chart:", clip)
for ax, title in ((a, "Emissions, 1997\u20132005 = 100"), (b, "Gap: actual minus synthetic, in points")):
    ax.set_title(title, loc="left", fontsize=10.5, color=ink); ax.grid(axis="y", color="#e7e7e7", lw=1); ax.set_axisbelow(True); ax.tick_params(colors=ink2, length=0, labelsize=9); ax.set_xlim(t[0], t[-1])
    for k, v in ax.spines.items(): v.set_visible(k == "bottom"); v.set_color("#c2c2c2")
    ax.axvline(pd.Timestamp("2009-01-01"), color=ink2, lw=1, ls=(0, (4, 3))); ax.axvspan(t[0], pd.Timestamp("2005-12-31"), color="#f4f4f4", lw=0, zorder=0); ax.legend(loc="lower left", frameon=False, fontsize=9, labelcolor=ink)
a.text(pd.Timestamp("2009-03-01"), 121, "RGGI starts", fontsize=9, color=ink2, va="center"); a.text(pd.Timestamp("2005-10-01"), 121, "Model fit on these years", fontsize=9, color=ink2, ha="right", va="center")
fig.text(.07, .965, "RGGI states fell further than their synthetic match, but so did some other states", fontsize=13, color=ink, weight="bold")
fig.text(.07, .938, "Non-oil power-plant CO2, 12-month average" + (f". {len(clip)} donors run past the lower chart's edges." if clip else ""), fontsize=9.5, color=ink2)
fig.subplots_adjust(left=.07, right=.84, top=.89, bottom=.05, hspace=.16); fig.savefig(__file__.replace(".py", ".png"))
