"""Pre-2009 comparison: SCM vs SCM + covariates vs time series + covariates. No data after 2008.

Outcome: non-oil CO2 from plants that always reported (see scm_retest.md).
Everyone fits on 1998-2005 (weather starts in 1998) and predicts 2006-2008.
Main specs, fixed before running:
- SCM + covariates: covariate emphasis L chosen by fitting 1998-2002 and scoring 2003-2005.
- Time series: month effects + linear trend + heating + cooling + unemployment + gas price.
Exploratory: this does not change the retest verdict.

Run from the repo root: PYTHONPATH=. uv run --group experimentation python experimentation/pretest/compare_methods.py
"""
import numpy as np, pandas as pd
from scipy.optimize import nnls
from src.config.constants import US_STATE_ABBREVS, US_STATE_NAMES, MONTH_NAMES
from scm_retest import units, main_fuel, series, RGGI

TR, TE = ("1998-01", "2005-12"), ("2006-01", "2008-12")


def outcome():
    u = units(); u["main"] = main_fuel(u, 2008); a = u[u.arp & (u.main != "oil")].copy()
    a["silent"] = a.heatInput.where(~(a.co2Mass > 0), 0)
    c = a.groupby(["unit", "year"])[["silent", "heatInput"]].sum()
    bad = set(c[(c.silent > .1 * c.heatInput) & (c.heatInput > 0)].index.get_level_values(0))
    a = a[~a.unit.isin(bad)]
    y, X = series(a); w = a[a.year.between(1998, 2005)].groupby("state").co2Mass.sum()
    coal = a[a.year.between(1998, 2005) & a.main.eq("coal")].groupby("state").co2Mass.sum().reindex(w.index).fillna(0)
    return y, X, w, coal


def covariates():
    per = lambda d: pd.PeriodIndex([f"{y}-{m:02d}" for y, m in zip(d.year, d.month)], freq="M")
    wide = lambda d, c: d.assign(p=per(d)).pivot(index="p", columns="state", values=c).loc["1998-01":"2008-12"]
    n = pd.read_csv("data/raw/noaa_dds_covariates.csv"); n["state"] = n.state.map(dict(zip(US_STATE_NAMES, US_STATE_ABBREVS))); n["month"] = n.month.map({m: i + 1 for i, m in enumerate(MONTH_NAMES)})
    n = n[n.year <= 2008]; cool = wide(n, "cooling"); cool = cool.fillna(cool.groupby(cool.index.month).transform("mean"))  # Jan and Jun 1998 missing
    f = pd.read_csv("data/raw/fred_economic_covariates.csv"); f = f[f.year <= 2008]
    g = pd.read_csv("data/raw/eia_natural_gas_prices_monthly_by_state.csv"); g = g[(g.process == "PCS") & (g.period <= "2008-12")]
    g = g.assign(state=g.duoarea.str[1:], year=g.period.str[:4].astype(int), month=g.period.str[5:].astype(int)); g = g[g.state.isin(US_STATE_ABBREVS)]
    return dict(heating=wide(n, "heating"), cooling=cool, unemp=wide(f, "URN"), gas=wide(g, "value"), permits=np.log(wide(f, "BPPRIV")), exports=np.log(wide(f, "EXPTOT")))


y, X, wt, coal = outcome(); C = covariates(); D = list(X)
R = wt.reindex(RGGI).fillna(0); R = R / R.sum()
Y = X.copy(); Y["RGGI"] = y; Y = Y.loc["1998-01":"2008-12"]
C = {k: v[D].assign(RGGI=v[RGGI] @ R) for k, v in C.items()}           # region = CO2-weighted average
share = (coal / wt)[D]; share["RGGI"] = coal.reindex(RGGI).fillna(0).sum() / wt.reindex(RGGI).sum()


def score(g): 
    t = g.loc[slice(*TE)]; return dict(miss=t.mean(), abs_err=t.abs().mean(), **{str(k): v for k, v in t.groupby(t.index.year).mean().items()})


def predictors(tr):
    P = pd.DataFrame({k: C[k].loc[slice(*tr)].mean() for k in ("heating", "cooling", "unemp", "gas")}); P["coal"] = share
    for k in ("permits", "exports"): v = C[k].loc[slice(*tr)]; P[k] = v.iloc[-12:].mean() - v.iloc[:12].mean()   # growth, so size does not matter
    return (P - P.loc[D].mean()) / P.loc[D].std()


def scm(unit, L=0.0, tr=TR, P=None):
    pool = [d for d in D if d != unit]; Z = 100 * Y / Y.loc[slice(*tr)].mean(); A, b = Z[pool].loc[slice(*tr)].values, Z[unit].loc[slice(*tr)].values
    rows, rhs = [A / np.sqrt(len(b)) / b.std()], [b / np.sqrt(len(b)) / b.std()]
    if L: P = predictors(tr) if P is None else P; rows.append(np.sqrt(L / P.shape[1]) * P.loc[pool].T.values); rhs.append(np.sqrt(L / P.shape[1]) * P.loc[unit].values)
    w, _ = nnls(np.vstack(rows + [1e3 * np.ones(len(pool))]), np.concatenate(rhs + [[1e3]]), maxiter=20000); w = pd.Series(w / w.sum(), pool)
    return Z[unit] - Z[pool] @ w, w


def ts(unit, covs=("heating", "cooling", "unemp", "gas"), trend=True, donors=False, tr=TR):
    Z = 100 * Y / Y.loc[slice(*tr)].mean(); idx = Z.index
    M = pd.get_dummies(idx.month).astype(float).set_index(idx); M.columns = [f"m{c}" for c in M]
    if trend: M["trend"] = np.arange(len(idx)) / 12
    for k in covs: M[k] = C[k][unit]
    if donors: M["donors"] = Z[[d for d in D if d != unit]].mean(axis=1)
    b, *_ = np.linalg.lstsq(M.loc[slice(*tr)].values, Z[unit].loc[slice(*tr)].values, rcond=None)
    return Z[unit] - M @ b, pd.Series(b, M.columns)


if __name__ == "__main__":
    P = predictors(TR); print("covariates in donor SD units, region:", P.loc["RGGI"].round(2).to_dict())
    grid = [0, .1, .3, 1, 3, 10]; Pv = predictors(("1998-01", "2002-12"))
    val = {L: np.sqrt((scm("RGGI", L, ("1998-01", "2002-12"), Pv)[0].loc["2003-01":"2005-12"] ** 2).mean()) for L in grid}
    best = min(val, key=val.get); print("2003-05 validation error by L:", {k: round(v, 1) for k, v in val.items()}, "-> L =", best)
    M = {"SCM, CO2 only": lambda s: scm(s), f"SCM + covariates (L={best})": lambda s: scm(s, best, P=P), **{f"SCM + covariates (L={L})": (lambda s, L=L: scm(s, L, P=P)) for L in (1, 10) if L != best},
         "TIME SERIES main (trend + 4 covs)": lambda s: ts(s), "time series, months + trend only": lambda s: ts(s, ()), "time series, no trend": lambda s: ts(s, trend=False),
         "time series + permits, exports": lambda s: ts(s, ("heating", "cooling", "unemp", "gas", "permits", "exports")),
         "time series main + donor average": lambda s: ts(s, donors=True), "donor average + months (DiD-like)": lambda s: ts(s, (), False, True)}
    out = []
    for n, m in M.items():
        g = m("RGGI")[0]; r = score(g); p = pd.DataFrame({s: score(m(s)[0]) for s in D}).T
        out.append(dict(method=n, fit_err=np.sqrt((g.loc[slice(*TR)] ** 2).mean()), **r, donor_miss_med=p.miss.abs().median(), donor_miss_p90=p.miss.abs().quantile(.9), donor_abs_med=p.abs_err.median(), donor_bias=p.miss.mean(), donors_smaller=(p.miss.abs() < abs(r["miss"])).sum()))
    print(pd.DataFrame(out).set_index("method").round(1).to_string())
    for L in (0, best, 10):
        w = scm("RGGI", L, P=P)[1]; print(f"\nweights L={L}", w[w > .03].sort_values(ascending=False).round(2).to_dict()); print(" covariate gap (SD):", (P.loc["RGGI"] - w @ P.loc[w.index]).round(2).to_dict())
    b = ts("RGGI")[1]; print("\ntime series coefficients", b[["trend", "heating", "cooling", "unemp", "gas"]].round(3).to_dict())
    print("region covariates by year"); print(pd.DataFrame({k: C[k]["RGGI"].groupby(C[k].index.year).mean() for k in ("unemp", "gas")}).round(1).T.to_string())
    for st in ("1998-01", "2000-01", "2001-01"):
        for en in ("2004-12", "2005-12"):
            g = ts("RGGI", tr=(st, en))[0]; print("time series fit", st, en, {k: round(v, 1) for k, v in score(g).items()})
