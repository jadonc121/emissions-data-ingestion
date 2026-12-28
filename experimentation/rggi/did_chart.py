"""Detail on the nine-state placebos and the DID vs SCM chart. Run: PYTHONPATH=. uv run --group experimentation python experimentation/rggi/did_chart.py"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd
from experimentation.rggi.rggi_did import *

sample = main_sample(load_units()); region, donors = split(sample)
r2, d2 = split(sample[~sample.facilityName.str.contains(CLOSED)])
near = nine_state_groups(list(donors))["neighboring"]; M = {"SCM": scm_gap, "DID": did_gap}
own = {k: f(region, donors) for k, f in M.items()}; G = {k: group_gaps(donors, near, f) for k, f in M.items()}; one = {k: placebo_gaps(region, donors, f) for k, f in M.items()}
rmse = lambda g, w: np.sqrt((g.loc[slice(*w)] ** 2).mean())
share = lambda v, me: f"{(1 + (v >= me).sum())}/{1 + len(v)}"
for k in M:
    for lab, w in {**WINDOWS, "2006-2008 (no policy)": ("2006-01", "2008-12")}.items():
        m, me = G[k].loc[slice(*w)].mean(), own[k].loc[slice(*w)].mean(); ratio, rme = rmse(G[k], w) / rmse(G[k], TRAIN), rmse(own[k], w) / rmse(own[k], TRAIN)
        low = near[m.idxmin()]
        print(f"{k} {lab}: region {me:+.1f} | groups min {m.min():+.1f} max {m.max():+.1f} | as large {share(m.abs(), abs(me))} | ratio region {rme:.1f}, as high {share(ratio, rme)} | lowest group {low}")
    a, b = scm_gap(r2, d2) if k == "SCM" else did_gap(r2, d2), group_gaps(d2, near, M[k])
    print(f"  {k} without closed plants:", {lab: (round(a.loc[slice(*w)].mean(), 1), share(b.loc[slice(*w)].mean().abs(), abs(a.loc[slice(*w)].mean()))) for lab, w in WINDOWS.items()})
best = 0  # most groups that share no state: how many truly separate placebos there are
rng = np.random.default_rng(0)
for _ in range(2000):
    used, n = set(), 0
    for i in rng.permutation(len(near)):
        if not used & set(near[i]): used |= set(near[i]); n += 1
    best = max(best, n)
print("neighboring groups sharing no state, at most:", best)
for n in (1, 3, 6, 9):
    g = [list(rng.choice(donors.columns, n, replace=False)) for _ in range(150)]; m = group_gaps(donors, g, scm_gap).loc[slice(*PRIMARY)].mean().abs(); print(f"SCM 2009-13, random groups of {n}: 90% within {m.quantile(.9):.1f}, as large {(m >= abs(own['SCM'].loc[slice(*PRIMARY)].mean())).mean():.2f}")

ink, ink2, blue, orange, green, gray = "#191919", "#666666", "#257de0", "#f47230", "#00b894", "#b5b5b5"
act = 100 * region / region.loc[slice(*TRAIN)].mean(); roll = lambda s: s.rolling(12).mean().dropna()
fig, (a, b) = plt.subplots(2, 1, figsize=(9, 8), dpi=150, gridspec_kw={"height_ratios": [1.25, 1]})
ends = []
for n, s, c in (("DID comparison", act - own["DID"], green), ("Synthetic control", act - own["SCM"], orange), ("Actual RGGI states", act, blue)):
    r = roll(s); t = r.index.to_timestamp(); a.plot(t, r, color=c, lw=2, label=n); a.plot(t[-1], r.iloc[-1], "o", ms=8, color=c, mec="white", mew=2, clip_on=False); ends.append([n, r.iloc[-1], r.iloc[-1]])
ends.sort(key=lambda e: e[1])
for i in (1, 2): ends[i][2] = max(ends[i][2], ends[i - 1][2] + 9)
for n, v, h in ends: a.annotate(f"{n}\n{v:.0f}", (t[-1], h), xytext=(10, 0), textcoords="offset points", va="center", fontsize=9, color=ink)
a.axvspan(t[0], pd.Timestamp("2005-12-31"), color="#f4f4f4", lw=0, zorder=0); a.axvline(pd.Timestamp("2009-01-01"), color=ink2, lw=1, ls=(0, (4, 3)))
a.text(pd.Timestamp("2009-03-01"), 121, "RGGI starts", fontsize=9, color=ink2, va="center"); a.text(pd.Timestamp("2005-10-01"), 121, "Before period", fontsize=9, color=ink2, ha="right", va="center")
a.set_xlim(t[0], t[-1]); a.set_ylim(40, 125); a.grid(axis="y", color="#e7e7e7", lw=1); a.legend(loc="lower left", frameon=False, fontsize=9, labelcolor=ink); a.set_title("Emissions, 12-month average, 1997\u20132005 = 100", loc="left", fontsize=10.5, color=ink)
rows = [("Synthetic control:\nsingle states", one["SCM"].drop(columns=REGION), "SCM"), ("Synthetic control:\nnine-state groups", G["SCM"], "SCM"), ("DID:\nsingle states", one["DID"].drop(columns=REGION), "DID"), ("DID:\nnine-state groups", G["DID"], "DID")]
for i, (n, g, k) in enumerate(rows):
    m = g.loc[slice(*PRIMARY)].mean(); y = 3 - i
    b.scatter(m, y + rng.uniform(-.17, .17, len(m)), s=34, color=gray, edgecolor="white", lw=.7, label="No policy (placebo)" if i == 0 else None, zorder=2)
    b.scatter(own[k].loc[slice(*PRIMARY)].mean(), y, s=95, color=blue, edgecolor="white", lw=1.5, label="RGGI states" if i == 0 else None, zorder=3)
b.set_yticks([3, 2, 1, 0], [r[0] for r in rows]); b.set_ylim(-.6, 3.6); b.axvline(0, color="#8a8a8a", lw=1, zorder=1); b.grid(axis="x", color="#e7e7e7", lw=1); b.set_xlim(-45, 45); b.legend(loc="lower right", frameon=False, fontsize=9, labelcolor=ink)
b.set_xticks(range(-40, 41, 10), [str(v).replace("-", "\u2212") for v in range(-40, 41, 10)]); b.set_title("Average gap in 2009\u20132013, in points", loc="left", fontsize=10.5, color=ink)
for ax in (a, b):
    ax.set_axisbelow(True); ax.tick_params(colors=ink2, length=0, labelsize=9)
    for s, v in ax.spines.items(): v.set_visible(s == "bottom"); v.set_color("#c2c2c2")
fig.text(.145, .965, "Both methods agree, and the choice of placebo matters more", fontsize=13, color=ink, weight="bold"); fig.text(.145, .94, "Non-oil power-plant CO2", fontsize=9.5, color=ink2)
fig.subplots_adjust(left=.145, right=.84, top=.89, bottom=.05, hspace=.2); fig.savefig(__file__.replace(".py", ".png"))
