"""Simple difference-in-differences (DID) for RGGI, to compare with the synthetic control.

SETUP, WRITTEN BEFORE RUNNING (the synthetic control result was already known)
- Same plants, 31 donor states, before period (1997-2005) and after periods as rggi.py.
- Each unit is indexed so its 1997-2005 average is 100.
- DID estimate = (region's change) minus (plain average of the donors' changes). Because every
  unit averages 100 before, this equals the average after-period gap between region and donors.
- Main placebo: treat each donor as if it had joined RGGI, as in rggi.py, with the same cutoffs.
- DID assumes both groups would have moved in parallel without the policy. Two tests on
  pre-2009 data: the difference in 1997-2005 trends, and a fake policy starting January 2006.
This is a comparison and cannot change the verdict in rggi.py.

Extra placebos, for DID and synthetic control: groups of nine donors added together, since RGGI is
a nine-state total and totals are steadier than single states. Random groups probably understate
the noise (their states share fewer regional shocks); neighboring groups are closer to RGGI.

Run from the repo root: uv run --group experimentation python -m experimentation.rggi.rggi_did
"""
import numpy as np
import pandas as pd

from experimentation.rggi.rggi import CLOSED, PRIMARY, REGION, SECONDARY, TRAIN, split
from experimentation.rggi.scm import fit, placebo_gaps, summarize
from experimentation.rggi.rggi_panel import load_units, main_sample

WINDOWS = {"2009-2013": PRIMARY, "2014-2019": SECONDARY}
# Approximate state centers (latitude, longitude), used only to form neighboring groups
CENTERS = {
    "AL": (32.8, -86.8), "AR": (34.8, -92.4), "AZ": (34.3, -111.7), "CO": (39.0, -105.5), "FL": (28.6, -82.4),
    "GA": (32.6, -83.4), "IA": (42.0, -93.5), "IL": (40.0, -89.2), "IN": (39.9, -86.3), "KS": (38.5, -98.4),
    "KY": (37.5, -85.3), "LA": (31.0, -92.0), "MI": (44.3, -85.4), "MN": (46.3, -94.3), "MO": (38.4, -92.5),
    "MS": (32.7, -89.7), "MT": (47.0, -109.6), "NC": (35.5, -79.4), "ND": (47.4, -100.5), "NE": (41.5, -99.8),
    "NM": (34.4, -106.1), "NV": (39.3, -116.6), "OK": (35.6, -97.5), "SC": (33.9, -80.9), "SD": (44.4, -100.2),
    "TN": (35.9, -86.4), "TX": (31.5, -99.3), "UT": (39.3, -111.7), "WA": (47.4, -120.4), "WI": (44.6, -90.0),
    "WY": (43.0, -107.6),
}


def did_gap(y: pd.Series, x: pd.DataFrame, train: tuple[str, str] = TRAIN, pooled: bool = False) -> pd.Series:
    """Indexed series minus the donors' average. pooled adds donors' tons first, so big states count more."""
    before = slice(*train)
    comparison = x.sum(axis=1) if pooled else (x / x.loc[before].mean()).mean(axis=1)
    return 100 * y / y.loc[before].mean() - 100 * comparison / comparison.loc[before].mean()


def scm_gap(y: pd.Series, x: pd.DataFrame) -> pd.Series:
    return fit(y, x, TRAIN)[0]


def trend(gaps: pd.DataFrame, span: tuple[str, str] = TRAIN) -> pd.Series:
    """Yearly drift of each unit's gap within the span, in points per year."""
    g = gaps.loc[slice(*span)].groupby(gaps.loc[slice(*span)].index.year).mean()
    return pd.Series(np.polyfit(g.index, g.values, 1)[0], index=g.columns)


def nine_state_groups(names: list[str], n_random: int = 300) -> dict[str, list[list[str]]]:
    """Random groups of nine donors, and each donor with its eight nearest (duplicates removed)."""
    rng = np.random.default_rng(0)
    near = set()
    for s in names:
        lat, lon = CENTERS[s]
        dist = {t: (CENTERS[t][0] - lat) ** 2 + ((CENTERS[t][1] - lon) * np.cos(np.radians(lat))) ** 2 for t in names}
        near.add(tuple(sorted(sorted(dist, key=dist.get)[:9])))
    return {"random": [list(rng.choice(names, 9, replace=False)) for _ in range(n_random)], "neighboring": [list(g) for g in sorted(near)]}


def group_gaps(donors: pd.DataFrame, groups: list[list[str]], method) -> pd.DataFrame:
    """Treat each group's total as if it had joined RGGI, compared with the remaining donors."""
    return pd.DataFrame({i: method(donors[g].sum(axis=1), donors.drop(columns=g)) for i, g in enumerate(groups)})


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    sample = main_sample(load_units())
    region, donors = split(sample)
    r2, d2 = split(sample[~sample.facilityName.str.contains(CLOSED)])
    did = placebo_gaps(region, donors, did_gap)
    scm = placebo_gaps(region, donors, scm_gap)
    versions = {
        "SCM main": (scm, TRAIN),
        "DID MAIN": (did, TRAIN),
        "DID, big donors count more": (placebo_gaps(region, donors, lambda y, x: did_gap(y, x, pooled=True)), TRAIN),
        "DID, before period 1997-2008": (placebo_gaps(region, donors, lambda y, x: did_gap(y, x, ("1997-01", "2008-12"))), ("1997-01", "2008-12")),
        "DID, without Lovett and Russell": (placebo_gaps(r2, d2, did_gap), TRAIN),
    }
    rows = []
    for label, window in WINDOWS.items():
        for name, (g, train) in versions.items():
            m = g.loc[slice(*window)].mean()
            rows.append({"window": label, "model": name, **summarize(g, train, window), "p_negative_only": (m <= m[REGION]).mean()})
    print(pd.DataFrame(rows).set_index(["window", "model"]).round(3).to_string())

    print("\nPRE-2009 TESTS")
    for name, g in (("DID", did), ("SCM", scm)):
        t, fake = trend(g), summarize(g, TRAIN, ("2006-01", "2008-12"))
        print(f"  {name}: 1997-2005 drift {t[REGION]:+.2f} points a year, share of units drifting as much {(t.abs() >= abs(t[REGION])).mean():.2f}, donors' typical {t.drop(REGION).abs().median():.2f};"
              f" fake 2006 policy {fake['gap']:+.1f}, p {fake['p_gap']:.2f}")
        print("   yearly gap", g[REGION].groupby(g.index.year).mean().round(0).astype(int).to_dict())
        for label, w in WINDOWS.items():
            m = g.loc[slice(*w)].mean()
            print(f"   {label} typical (median) placebo size {m.drop(REGION).abs().median():.1f}; at least as negative:", m[m <= m[REGION]].sort_values().round(0).to_dict())

    print("\nNINE-STATE PLACEBOS (extra)")
    for kind, groups in nine_state_groups(list(donors)).items():
        for name, method, own in (("DID", did_gap, did), ("SCM", scm_gap, scm)):
            g = group_gaps(donors, groups, method)
            err = np.sqrt((g.loc[slice(*TRAIN)] ** 2).mean()).median()
            for label, w in WINDOWS.items():
                m, me = g.loc[slice(*w)].mean(), own[REGION].loc[slice(*w)].mean()
                print(f"  {kind:<11} {name} {label}: region {me:+.1f}; {len(groups)} groups, 90% within {m.abs().quantile(.9):.1f}, as large {(1 + (m.abs() >= abs(me)).sum()) / (1 + len(m)):.3f}, fit error median {err:.1f}")
