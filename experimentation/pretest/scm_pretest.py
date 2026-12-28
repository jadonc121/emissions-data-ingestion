"""Pre-2009 synthetic control feasibility test. Never reads rows after 2008.

Run from the repo root: uv run --group experimentation python experimentation/pretest/scm_pretest.py
"""
import numpy as np, pandas as pd
from scipy.optimize import nnls

RGGI = "CT DE ME MD MA NH NY RI VT".split()
EXCLUDED = RGGI + "NJ PA VA WV OH CA HI AK DC PR".split()


def load(path="data/raw/cam_emissions_monthly_by_state.csv"):
    d = pd.read_csv(path)
    d = d[d.year.between(1997, 2008)]
    d.index = pd.PeriodIndex.from_fields(year=d.year, month=d.month, freq="M")
    w = d.pivot_table(index=d.index, columns="state", values="co2Mass", aggfunc="sum", min_count=1).sort_index()
    donors = [s for s in w if s not in EXCLUDED and w[s].notna().all()]
    dropped = [s for s in w if s not in EXCLUDED and w[s].isna().any()]
    return w[RGGI].sum(axis=1), w[donors], dropped


def fit(y, X, penalty=1e4):
    """Weights >= 0 that sum to 1 and minimise squared error (NNLS with a heavy sum-to-one row)."""
    w, _ = nnls(np.vstack([X.values, penalty * np.ones(X.shape[1])]), np.append(y.values, penalty), maxiter=10000)
    assert abs(w.sum() - 1) < 1e-3, w.sum()
    return pd.Series(w / w.sum(), X.columns)


def run(y, X, train=("1997-01", "2005-12"), test=("2006-01", "2008-12")):
    """Index to the training mean, fit on train, score on test. Gaps are % of the training mean."""
    a, b = slice(*train), slice(*test)
    y, X = 100 * y / y.loc[a].mean(), 100 * X / X.loc[a].mean()
    w = fit(y.loc[a], X.loc[a])
    synth = X @ w
    g = y - synth
    return dict(w=w, y=y, synth=synth, gap=g, train_rmse=np.sqrt((g.loc[a] ** 2).mean()), mean_gap=g.loc[b].mean(),
                mae=g.loc[b].abs().mean(), rmse=np.sqrt((g.loc[b] ** 2).mean()))


def placebos(X, **k):
    return pd.DataFrame({s: {m: v for m, v in run(X[s], X.drop(columns=s), **k).items() if m in ("train_rmse", "mean_gap", "mae", "rmse")}
                         for s in X}).T


def chart(r, path, title="The synthetic region misses the drop that came before RGGI",
          sub="Power-plant CO2, 12-month average, 1997\u20132005 = 100. RGGI began January 2009.", ylim=(80, 115)):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, ink2 = "#191919", "#666666"
    a, b = (r[k].rolling(12).mean().dropna() for k in ("y", "synth"))
    t = a.index.to_timestamp()
    cut, end = pd.Timestamp("2006-01-01"), t[-1]
    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=160)
    ax.axvspan(cut, end, color="#f4f4f4", lw=0, zorder=0)
    for s, c, n in ((b, "#f47230", "Synthetic region"), (a, "#257de0", "Actual RGGI states")):
        ax.plot(t, s, color=c, lw=2, solid_capstyle="round", label=n)
        ax.plot(end, s.iloc[-1], "o", ms=8, color=c, mec="white", mew=2, clip_on=False)
        ax.annotate(f"{n}\n{s.iloc[-1]:.0f}", (end, s.iloc[-1]), xytext=(10, 0), textcoords="offset points", va="center", color=ink, fontsize=9)
    ax.set_ylim(*ylim); ax.set_xlim(t[0], end); ax.set_yticks(range(ylim[0], ylim[1] + 1, 5))
    ax.grid(axis="y", color="#e7e7e7", lw=1); ax.set_axisbelow(True); ax.tick_params(colors=ink2, length=0, labelsize=9)
    for k, v in ax.spines.items(): v.set_visible(k == "bottom"); v.set_color("#c2c2c2")
    ax.text(pd.Timestamp("2005-10-15"), ylim[1] - 1.4, "Weights chosen on these years", color=ink2, fontsize=9, ha="right", va="center")
    ax.text(pd.Timestamp("2006-02-15"), ylim[1] - 1.4, "Prediction checked here", color=ink2, fontsize=9, va="center")
    ax.legend(loc="lower left", frameon=False, fontsize=9, labelcolor=ink)
    fig.text(.06, .95, title, fontsize=13, color=ink, weight="bold")
    fig.text(.06, .905, sub, fontsize=9.5, color=ink2)
    fig.subplots_adjust(left=.06, right=.83, top=.87, bottom=.08); fig.savefig(path)


if __name__ == "__main__":
    y, X, dropped = load()
    print("donors", X.shape[1], list(X), "| dropped for missing months:", dropped)
    r = run(y, X)
    f = lambda r: {k: round(float(r[k]), 2) for k in ("train_rmse", "mean_gap", "mae", "rmse")}
    print("MAIN", f(r)); print(r["w"][r["w"] > .005].sort_values(ascending=False).round(3).to_dict())
    an = lambda s: s.groupby(s.index.year).mean().round(1)
    print(pd.DataFrame({"actual": an(r["y"]), "synth": an(r["synth"]), "gap": an(r["gap"])}).T.to_string())
    chart(r, __file__.replace(".py", ".png"))
    p = placebos(X)
    print("PLACEBOS median", p.abs().median().round(2).to_dict())
    for m in ("train_rmse", "mean_gap", "mae", "rmse"):
        print(m, "share of donors with smaller error:", round((p[m].abs() < abs(r[m])).mean(), 2))
    print(p.round(1).sort_values("mean_gap").to_string())
    print("\nSENSITIVITY")
    full = run(y, X, train=("1997-01", "2008-12")); print("fit on all 1997-2008", f(full), full["w"][full["w"] > .02].round(2).to_dict())
    print(pd.DataFrame({"gap": an(full["gap"])}).T.to_string())
    for st in ("1999-01", "2001-01"): print("train from", st, f(run(y, X, train=(st, "2005-12"))))
    Y12, X12 = y.rolling(12).mean().dropna(), X.rolling(12).mean().dropna()
    print("12-mo average", f(run(Y12, X12, train=("1997-12", "2005-12"))))
    loo = {s: run(y, X.drop(columns=s))["mean_gap"] for s in r["w"][r["w"] > .02].index}
    print("leave-one-donor-out mean gap", {k: round(v, 1) for k, v in loo.items()})
