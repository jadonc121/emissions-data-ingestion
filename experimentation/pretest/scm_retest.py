"""One retry of the pre-2009 test, on a consistent set of non-oil plants.

RULES FIXED BEFORE RUNNING (2026-12-28)
- Same nine RGGI states, same 31 donors, same weights method, same split
  (fit 1997-2005, predict 2006-2008) as scm_pretest.py.
- Plants: Acid Rain Program units (ever flagged ARP in 1997-2008).
- Fuel: each unit's main fuel by heat input over 1997-2008; oil units are removed.
- PASS needs both: (1) average 2006-2008 miss within 5%;
  (2) 1997-2005 monthly error no worse than the donor median.
- One retry only. Everything under SENSITIVITY is context and cannot change the verdict.

Run from the repo root: uv run --group experimentation python experimentation/pretest/scm_retest.py
"""
import numpy as np, pandas as pd
from scm_pretest import run, placebos, chart
from fetch_units import OUT, RGGI, DONORS


def fuel(s):
    s = s.fillna("").str.lower()
    return np.select([s.str.contains("coal|coke"), s.str.contains("oil|diesel|petrol"), s.str.contains("gas")], ["coal", "oil", "gas"], "other")


def units():
    u = pd.read_csv(OUT, low_memory=False)
    assert u.year.max() <= 2008
    u["unit"] = u.facilityId.astype(str) + "_" + u.unitId.astype(str)
    u["fuel"] = fuel(u.primaryFuelInfo)
    u["arp"] = u.programCodeInfo.fillna("").str.contains("ARP").groupby(u.unit).transform("max")
    return u


def main_fuel(u, last):
    h = u[u.year <= last].groupby(["unit", "fuel"]).heatInput.sum().reset_index().sort_values("heatInput")
    m = h.drop_duplicates("unit", keep="last").set_index("unit").fuel
    return u.unit.map(m).fillna(u.fuel)


def series(u):
    w = u.pivot_table(index=["year", "month"], columns="state", values="co2Mass", aggfunc="sum", min_count=1)
    w.index = pd.PeriodIndex([f"{y}-{m:02d}" for y, m in w.index], freq="M")
    w = w.sort_index()
    ok = [s for s in DONORS if s in w and w[s].notna().all()]
    if len(ok) < len(DONORS): print("  donors with missing months, dropped:", sorted(set(DONORS) - set(ok)))
    return w[[s for s in RGGI if s in w]].sum(axis=1), w[ok]


def line(n, r): print(f"{n:<46} donors {len(r['w'])}  1997-2005 error {r['train_rmse']:.1f}  2006-08 miss {r['mean_gap']:+.1f}")


if __name__ == "__main__":
    u = units(); u["main"] = main_fuel(u, 2008); a = u[u.arp]
    y, X = series(a[a.main != "oil"]); r = run(y, X); p = placebos(X)
    line("RETEST (ARP, non-oil)", r)
    c1, c2 = abs(r["mean_gap"]) <= 5, r["train_rmse"] <= p.train_rmse.median()
    print(f"donor medians: error {p.train_rmse.median():.1f}, miss {p.mean_gap.abs().median():.1f}")
    print(f"donors with smaller error {(p.train_rmse < r['train_rmse']).sum()}, smaller miss {(p.mean_gap.abs() < abs(r['mean_gap'])).sum()} of {len(p)}")
    print("rule 1 (miss within 5):", c1, "| rule 2 (fit <= donor median):", c2, "| VERDICT:", "PASS" if c1 and c2 else "FAIL")
    print("weights", r["w"][r["w"] > .005].sort_values(ascending=False).round(2).to_dict())
    print(pd.DataFrame({k: r[k].groupby(r[k].index.year).mean().round(1) for k in ("y", "synth", "gap")}).T.to_string())
    chart(r, __file__.replace(".py", ".png"), "Without oil plants, the synthetic region tracks better but still swings",
          "Non-oil power-plant CO2, 12-month average, 1997\u20132005 = 100. RGGI began January 2009.", (85, 125))

    print("\nYEARLY GAPS (the pass rule averages these, so opposite misses cancel)")
    P = {s: run(X[s], X.drop(columns=s))["gap"] for s in X}
    yr = lambda g: g.loc["2006-01":"2008-12"].groupby(g.loc["2006-01":"2008-12"].index.year).mean()
    G = pd.DataFrame({s: yr(g) for s, g in P.items()}); me = yr(r["gap"])
    print("region", me.round(1).to_dict(), "| donor median size", G.abs().median(axis=1).round(1).to_dict(), "| donor 90th pct", G.abs().quantile(.9, axis=1).round(1).to_dict())
    print("largest yearly gap: region %.1f, donor median %.1f, donors smaller %d of %d" % (me.abs().max(), G.abs().max().median(), (G.abs().max() < me.abs().max()).sum(), G.shape[1]))
    sw = lambda v: v[2008] - v[[2006, 2007]].mean()
    print("change from 2006-07 to 2008: region %.1f, donor median size %.1f, donors smaller %d" % (sw(me), G.apply(sw).abs().median(), (G.apply(sw).abs() < abs(sw(me))).sum()))
    print("monthly abs error 2006-08: region %.1f, donor median %.1f" % (r["mae"], p.mae.median()))
    print("3-year average gap, donors: 80%% within %.1f, 90%% within %.1f, 95%% within %.1f" % tuple(p.mean_gap.abs().quantile([.8, .9, .95])))
    q3 = r["gap"].loc["2006-01":"2008-12"]; print("quarterly gaps:", q3.groupby([q3.index.year, q3.index.quarter]).mean().round(0).tolist())

    print("\nSENSITIVITY")
    line("ARP, all fuels", run(*series(a)))
    a2 = a.assign(m5=main_fuel(a, 2005)); line("ARP non-oil, fuel labelled on 1997-2005", run(*series(a2[a2.m5 != "oil"])))
    line("ARP coal only", run(*series(a[a.main == "coal"])))
    for t in r["w"][r["w"] > .05].index: line(f"without {t}", run(y, X.drop(columns=t)))
    for st in ("1999-01", "2001-01"): line(f"fit from {st}", run(y, X, train=(st, "2005-12")))
    rng = np.random.default_rng(0)
    g = [run(y, X[rng.choice(X.columns, 20, replace=False)])["mean_gap"] for _ in range(300)]
    print("300 random 20-donor pools: median %.1f, 95%% range %.1f to %.1f, within 5: %.2f" % (np.median(g), *np.percentile(g, [2.5, 97.5]), np.mean(np.abs(g) <= 5)))
    print("\nregion CO2 by main fuel, M tons"); q = a[a.state.isin(RGGI)]
    print((q.pivot_table(index="main", columns="year", values="co2Mass", aggfunc="sum") / 1e6).round(1).to_string())
    print("months with fuel but no CO2, % of fuel:", round(100 * q.heatInput.where(~(q.co2Mass > 0), 0).sum() / q.heatInput.sum(), 2))
