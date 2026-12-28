"""How much do the donor choice and the pre-period fit matter? Uses only 1997-2008 state CO2.

Run from the repo root: uv run --group experimentation python experimentation/pretest/donor_sensitivity.py
"""
import numpy as np, pandas as pd
from scm_pretest import load, run, RGGI

y, X, _ = load()
d = pd.read_csv("data/raw/cam_emissions_monthly_by_state.csv"); d = d[d.year.between(1997, 2008)]
d.index = pd.PeriodIndex.from_fields(year=d.year, month=d.month, freq="M")
W = d.pivot_table(index=d.index, columns="state", values="co2Mass", aggfunc="sum", min_count=1).sort_index()
show = lambda n, r: print(f"{n:<44} donors {len(r['w']):>2}  pre-period error {r['train_rmse']:.1f}  2006-08 miss {r['mean_gap']:+.1f}")

base = run(y, X); show("Main test", base)
near = ["PA", "VA", "WV", "OH"]
show("+ 4 neighbors", run(y, W[list(X) + near]))
show("+ neighbors, NJ and CA (all complete states)", run(y, W[list(X) + near + ["NJ", "CA"]]))
show("- Midwest/South PJM states (IL IN KY MI NC TN)", run(y, X.drop(columns=["IL", "IN", "KY", "MI", "NC", "TN"])))
big = X.columns[X.mean() * 12 / 1e6 > 20]; show("Only donors above 20M tons a year", run(y, X[big]))
rng = np.random.default_rng(0)
g = np.array([run(y, X[rng.choice(X.columns, 20, replace=False)])["mean_gap"] for _ in range(500)])
print("500 random 20-state pools: miss median %.1f, 95%% range %.1f to %.1f, share within 5: %.3f" % (np.median(g), *np.percentile(g, [2.5, 97.5]), (abs(g) <= 5).mean()))

a = slice("1997-01", "2005-12"); Y, S = base["y"].loc[a], base["synth"].loc[a]
print("\nPre-period fit (monthly, index points)")
print("synthetic RMSE %.1f, R2 %.2f" % (np.sqrt(((Y - S) ** 2).mean()), 1 - ((Y - S) ** 2).sum() / ((Y - Y.mean()) ** 2).sum()))
season = Y.groupby(Y.index.month).transform("mean"); print("benchmark: region's own monthly averages RMSE %.1f" % np.sqrt(((Y - season) ** 2).mean()))
eq = (100 * X / X.loc[a].mean()).loc[a].mean(axis=1); print("benchmark: equal-weight donors RMSE %.1f" % np.sqrt(((Y - eq) ** 2).mean()))
