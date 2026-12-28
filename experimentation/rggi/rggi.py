"""Did CO2 from RGGI power plants fall more than in comparable states after January 2009?

RULES, WRITTEN BEFORE ANY POST-2008 PLANT DATA WAS OPENED (2026-12-28)

Setup
- Treated unit: total of the nine states in RGGI throughout. Donors: 31 states.
- Outcome: monthly CO2 from non-oil Acid Rain Program plants that always reported CO2.
- Main model: synthetic control on CO2 only, fit on 1997-2005. The RGGI agreement was signed in
  December 2005, so later months could already include early action.
- Windows: 2009-2013 (primary) and 2014-2019 (secondary, after the cap was cut).

A window counts as "fell more than comparable states" only if ALL of these hold:
1. The average gap is -10 points or lower (pre-2009 tests could not detect less).
2. p_gap <= 0.10: at most 3 of the 32 units, the region included, have a gap that large.
3. p_ratio <= 0.10: the same, after allowing for how well each unit fit before.
4. The gap stays negative with p_gap <= 0.10 in every check in CHECKS below.
Otherwise the answer is "inconclusive", and the model is not changed to get another answer.

Even a pass does not show that RGGI alone was the cause: cheap gas, the recession and CAIR came at
about the same time. Everything printed under CONTEXT is extra and cannot change the verdict.

One data fix was made after opening the data but before running the model: the renamed Astoria
boilers (see RENAMED in rggi_panel.py). It removes gas CO2 that was not really new.

Run from the repo root: uv run --group experimentation python -m experimentation.rggi.rggi
"""
import numpy as np
import pandas as pd

from experimentation.rggi.scm import fit, placebo_gaps, summarize
from experimentation.rggi.rggi_panel import DONOR_STATES, RGGI_STATES, load_units, main_sample, monthly_co2

REGION = "RGGI"
TRAIN = ("1997-01", "2005-12")
PRIMARY, SECONDARY = ("2009-01", "2013-12"), ("2014-01", "2019-12")
CLOSED = "Lovett|Russell"  # New York coal plants that closed in 2008 for reasons other than RGGI

# name: (fitting period, first month counted, leave out the two closed plants)
CHECKS = {
    "Count from January 2008": (TRAIN, "2008-01", False),
    "Fit through 2007, count from January 2008": (("1997-01", "2007-12"), "2008-01", False),
    "Fit through 2008": (("1997-01", "2008-12"), "2009-01", False),
    "Without Lovett and Russell": (TRAIN, "2009-01", True),
}


def split(units: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame]:
    """Return the region's total and the donor table."""
    wide = monthly_co2(units)
    region = wide[[s for s in RGGI_STATES if s in wide]].sum(axis=1).rename(REGION)
    return region, wide[[s for s in DONOR_STATES if s in wide]]


def scm_gaps(target: pd.Series, donors: pd.DataFrame, train: tuple[str, str] = TRAIN) -> pd.DataFrame:
    """Gaps for the region and every placebo, using CO2 only."""
    return placebo_gaps(target, donors, lambda y, x: fit(y, x, train)[0])


def run(sample: pd.DataFrame) -> dict:
    """Run the main model, all checks, and apply the rules."""
    region, donors = split(sample)
    gaps = scm_gaps(region, donors)
    out = {"gaps": gaps, "weights": fit(region, donors, TRAIN)[1], "region": region, "donors": donors, "verdict": {}}
    rows = []
    for label, window in (("2009-2013", PRIMARY), ("2014-2019", SECONDARY)):
        main = summarize(gaps, TRAIN, window)
        rows.append({"window": label, "model": "MAIN", **main})
        checks = []
        for name, (train, start, drop) in CHECKS.items():
            r, d = split(sample[~sample.facilityName.str.contains(CLOSED)]) if drop else (region, donors)
            # an earlier start only matters for the first window
            span = (start, window[1]) if window is PRIMARY else window
            res = summarize(scm_gaps(r, d, train), train, span)
            rows.append({"window": label, "model": name, **res})
            checks.append(res["gap"] < 0 and res["p_gap"] <= 0.10)
        rules = [bool(r) for r in (main["gap"] <= -10, main["p_gap"] <= 0.10, main["p_ratio"] <= 0.10, all(checks))]
        out["verdict"][label] = (rules, "fell more than comparable states" if all(rules) else "inconclusive")
    out["table"] = pd.DataFrame(rows).set_index(["window", "model"])
    return out


def context(sample: pd.DataFrame, res: dict) -> None:
    """Print extra detail that cannot change the verdict."""
    region, donors, w = res["region"], res["donors"], res["weights"]
    mean = lambda g, span: g.loc[slice(*span)].mean()
    print("\nCONTEXT\nleave out one main donor (2009-13, 2014-19):")
    for s in w[w > 0.05].index:
        g = fit(region, donors.drop(columns=s), TRAIN)[0]
        print(f"  without {s}: {mean(g, PRIMARY):+.1f}, {mean(g, SECONDARY):+.1f}")
    rng = np.random.default_rng(0)
    pools = [fit(region, donors[rng.choice(donors.columns, 20, replace=False)], TRAIN)[0] for _ in range(300)]
    for label, span in (("2009-13", PRIMARY), ("2014-19", SECONDARY)):
        print(f"  300 random 20-donor pools, {label}: middle 95%", np.percentile([mean(g, span) for g in pools], [2.5, 97.5]).round(1))
    for f in ("coal", "gas"):
        r, d = split(sample[sample.main == f])
        d = d.loc[:, (d.loc[slice(*TRAIN)] > 0).mean() > 0.95]
        s = [summarize(scm_gaps(r, d), TRAIN, span) for span in (PRIMARY, SECONDARY)]
        print(f"  {f} plants only ({d.shape[1]} donors): fit error {s[0]['fit_error']:.1f},", ", ".join(f"{x['gap']:+.1f} (p {x['p_gap']:.2f})" for x in s))


if __name__ == "__main__":
    units = load_units()
    sample = main_sample(units)
    res = run(sample)
    pd.set_option("display.width", 200)
    print(res["table"].round(2).to_string())
    for label, (rules, verdict) in res["verdict"].items():
        print(f"{label}: rules 1-4 {rules} -> {verdict}")
    print("weights", res["weights"][res["weights"] > 0.005].sort_values(ascending=False).round(2).to_dict())
    g = res["gaps"].groupby(res["gaps"].index.year).mean()
    rank = (g.abs().ge(g[REGION].abs(), axis=0)).mean(axis=1)
    print(pd.DataFrame({"gap": g[REGION].round(1), "p_gap": rank.round(2)}).T.to_string())
    context(sample, res)
    parts = units[units.arp & units.reported & units.state.isin(RGGI_STATES)]
    print("\nregion CO2 by main fuel, M tons (oil is outside the model)")
    print((parts.pivot_table(index="main", columns="year", values="co2Mass", aggfunc="sum") / 1e6).round(1).to_string())
