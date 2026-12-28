"""Two other ways to build the RGGI counterfactual, as a cross-check on rggi.py.

Written before post-2008 data was opened. Neither can change the verdict in rggi.py.

1. Synthetic control that must also match covariates. The strength (3) was chosen on 1998-2005 data.
2. Time series regression on each unit's own history: month effects + trend + heating + cooling +
   gas price. Unemployment is left out because its pre-2009 coefficient had the wrong sign.

Both fit on 1998-2005 because weather data starts in 1998.
Run from the repo root: uv run --group experimentation python -m experimentation.rggi.rggi_comparison
"""
import numpy as np
import pandas as pd

from experimentation.rggi.rggi import PRIMARY, REGION, SECONDARY, TRAIN, split
from experimentation.rggi.scm import fit, placebo_gaps, summarize
from experimentation.rggi.rggi_panel import RGGI_STATES, load_covariates, load_units, main_sample

FIT = ("1998-01", "2005-12")
STRENGTH = 3


def region_covariates(sample: pd.DataFrame, donors: list[str]) -> dict[str, pd.DataFrame]:
    """Covariates for donors plus the region, weighting its states by their 1998-2005 CO2."""
    co2 = sample[sample.year.between(1998, 2005)].groupby("state").co2Mass.sum()
    w = co2.reindex(RGGI_STATES).fillna(0)
    w /= w.sum()
    return {k: v[donors].assign(**{REGION: v[RGGI_STATES] @ w}) for k, v in load_covariates().items()}


def predictor_table(sample: pd.DataFrame, cov: dict[str, pd.DataFrame], donors: list[str]) -> pd.DataFrame:
    """Average covariates over the fitting period, in donor standard deviations."""
    p = pd.DataFrame({k: cov[k].loc[slice(*FIT)].mean() for k in ("heating", "cooling", "unemployment", "gas_price")})
    early = sample[sample.year.between(1998, 2005)].copy()
    early["state"] = early.state.where(~early.state.isin(RGGI_STATES), REGION)
    total = early.groupby("state").co2Mass.sum()
    p["coal_share"] = (early[early.main == "coal"].groupby("state").co2Mass.sum() / total).reindex(p.index).fillna(0)
    for k in ("permits", "exports"):  # growth, so state size does not matter
        v = cov[k].loc[slice(*FIT)]
        p[k] = v.iloc[-12:].mean() - v.iloc[:12].mean()
    return (p - p.loc[donors].mean()) / p.loc[donors].std()


def time_series_gap(y: pd.Series, cov: dict[str, pd.DataFrame], names=("heating", "cooling", "gas_price")) -> pd.Series:
    """Actual minus an ordinary least squares forecast from the unit's own history."""
    y = y.loc["1998-01":]
    y = 100 * y / y.loc[slice(*FIT)].mean()
    x = pd.get_dummies(y.index.month).astype(float).set_index(y.index)
    x["trend"] = np.arange(len(y)) / 12
    for k in names:
        x[k] = cov[k][y.name]
    assert x.notna().all().all(), "missing covariates"
    beta, *_ = np.linalg.lstsq(x.loc[slice(*FIT)].values, y.loc[slice(*FIT)].values, rcond=None)
    return y - x.values @ beta


def all_methods(sample: pd.DataFrame) -> dict[str, tuple[pd.DataFrame, tuple[str, str]]]:
    """Gaps for the region and all placebos under each method, with each method's fitting period."""
    region, donors = split(sample)
    cov = region_covariates(sample, list(donors))
    pred = predictor_table(sample, cov, list(donors))
    return {
        "Synthetic control, CO2 only (main)": (placebo_gaps(region, donors, lambda y, x: fit(y, x, TRAIN)[0]), TRAIN),
        "Synthetic control + covariates": (placebo_gaps(region, donors, lambda y, x: fit(y, x, FIT, pred, STRENGTH)[0]), FIT),
        "Time series + weather, gas price": (placebo_gaps(region, donors, lambda y, x: time_series_gap(y, cov)), FIT),
    }


if __name__ == "__main__":
    rows = []
    for name, (gaps, train) in all_methods(main_sample(load_units())).items():
        for window in (PRIMARY, SECONDARY):
            rows.append({"method": name, "window": window[0][:4] + "-" + window[1][:4], **summarize(gaps, train, window)})
    print(pd.DataFrame(rows).set_index(["window", "method"]).sort_index().round(2).to_string())
