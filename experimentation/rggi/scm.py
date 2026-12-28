"""A small synthetic control: donor weights, gaps, and placebo tests.

All series are indexed so their average over the fitting period is 100. A gap is therefore in
points: -10 means 10% of the fitting-period average below the synthetic version.
"""
import numpy as np
import pandas as pd
from scipy.optimize import nnls

SUM_TO_ONE = 1e3  # large enough that the weights add to 1 to about six decimals


def fit(
    target: pd.Series,
    donors: pd.DataFrame,
    train: tuple[str, str],
    predictors: pd.DataFrame | None = None,
    strength: float = 0.0,
) -> tuple[pd.Series, pd.Series]:
    """Find donor weights that best track the target over the fitting period.

    Weights are zero or more and sum to 1, so the result is always a mix of real states.

    Args:
        target: Monthly series for the treated unit.
        donors: Monthly series for the donors, one column each.
        train: First and last month of the fitting period.
        predictors: Optional standardized covariates, one row per unit including target.name.
        strength: How much matching the covariates counts relative to matching the series.

    Returns:
        The gap (actual minus synthetic, all months) and the donor weights.
    """
    window = slice(*train)
    y = 100 * target / target.loc[window].mean()
    x = 100 * donors / donors.loc[window].mean()
    scale = np.sqrt(len(y.loc[window])) * y.loc[window].std()
    rows, goal = [x.loc[window].values / scale], [y.loc[window].values / scale]
    if predictors is not None and strength > 0:
        k = np.sqrt(strength / predictors.shape[1])
        rows.append(k * predictors.loc[donors.columns].T.values)
        goal.append(k * predictors.loc[target.name].values)
    rows.append(np.full((1, x.shape[1]), SUM_TO_ONE))
    goal.append([SUM_TO_ONE])
    solution, _ = nnls(np.vstack(rows), np.concatenate(goal), maxiter=20_000)
    weights = pd.Series(solution / solution.sum(), index=donors.columns)
    return y - x @ weights, weights


def placebo_gaps(target: pd.Series, donors: pd.DataFrame, method) -> pd.DataFrame:
    """Apply a method to the target, then to each donor as if it had been treated.

    Args:
        target: Monthly series for the treated unit.
        donors: Monthly series for the donors.
        method: Function (series, other_donors) -> gap series.

    Returns:
        One column of gaps per unit. The treated unit is first.
    """
    gaps = {target.name: method(target, donors)}
    gaps |= {s: method(donors[s], donors.drop(columns=s)) for s in donors}
    return pd.DataFrame(gaps)


def summarize(gaps: pd.DataFrame, train: tuple[str, str], window: tuple[str, str]) -> dict[str, float]:
    """Compare the treated unit's gap with the placebo gaps.

    Returns:
        gap: treated unit's average gap in the window, in points.
        fit_error: treated unit's root mean squared gap in the fitting period.
        p_gap: share of all units, itself included, with an average gap at least as large.
        p_ratio: same, for window error divided by fitting error. It discounts units whose
            synthetic version never fit well.
        noise_90: size of average gap that 90% of donors stay within, with no policy.
    """
    unit = gaps.columns[0]
    post, pre = gaps.loc[slice(*window)], gaps.loc[slice(*train)]
    mean = post.mean()
    pre_error = np.sqrt((pre**2).mean())
    ratio = np.sqrt((post**2).mean()) / pre_error
    return {
        "gap": mean[unit],
        "fit_error": pre_error[unit],
        "p_gap": (mean.abs() >= abs(mean[unit])).mean(),
        "p_ratio": (ratio >= ratio[unit]).mean(),
        "noise_90": mean.drop(unit).abs().quantile(0.9),
    }
