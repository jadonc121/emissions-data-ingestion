# Retest: synthetic control for RGGI without oil plants

**Date:** 2026-12-28 · **Answer: it passes the rule set in advance, but not comfortably.** Follows [scm_pretest.md](scm_pretest.md), which failed.

![Actual vs. synthetic non-oil emissions](scm_retest.png)

## What changed

The nine RGGI states, 31 donors, weights method and split (fit 1997–2005, predict 2006–2008) are the same as before. Only the plants counted are different.

| Decision | Why |
|---|---|
| Only plants that were ever in EPA's Acid Rain Program | They report CO2 far more consistently |
| No plants whose main fuel by heat input was oil | Donors have almost no oil plants, so they cannot copy the region's oil decline |
| Pass rule written into `scm_retest.py` before the data was downloaded | Stops the rule being adjusted to the result |

**Data:** plant-level monthly CO2 from EPA CAMPD, 1997–2008 only. It matches the state file exactly when added up.

## Result

| Rule | RGGI region | Limit | Met? |
|---|---|---|---|
| Average miss, 2006–2008 | +3.2% | within 5% | Yes |
| Monthly error, 1997–2005 | 6.0 | donor median, 6.3 | Yes, narrowly |

The first test missed by 14.0%, with an error of 8.0.

**Weights:** IL 41%, NC 16%, MS 7%, WY 7%, WA 7%, OK 5%, eight others 4% or less.

## Why the pass is weak

**The yearly misses partly cancel out.** The rule averaged three years, which hid this:

| | 2006 | 2007 | 2008 |
|---|---|---|---|
| Region's miss | +7.4 | +6.5 | −4.3 |
| Typical donor's miss (size) | 3.3 | 5.4 | 4.9 |

**Emissions turned down in 2008, one year before RGGI.** Compared with the synthetic region, they fell 11 points from 2006–07 to 2008. That swing is larger than for 29 of the 31 donors. The region's coal plants emitted 9% less in 2008 than in 2007. The recession or an early response to RGGI could explain it; this test cannot tell which. If the slide continued into 2009, it could look like a RGGI effect.

**Small effects will not be detectable.** With no policy at all, 1 in 10 donors missed by more than about 10% over three years. An estimated effect below roughly 10% should be called inconclusive.

## Is the pass robust?

| Variation | Average miss, 2006–2008 |
|---|---|
| Drop any one main donor | +2.0 to +6.8 (highest without Illinois) |
| Start fitting in 1999 or 2001 | +2.0, +2.2 |
| 300 random sets of 20 donors | +1.3 to +7.4 (middle 95%); 74% within 5 |
| Only plants that always reported CO2 | +2.0 |
| Label fuel using 1997–2005 only | +3.2 |
| Coal plants only (29 donors) | −5.3 |
| Keep oil plants | −14.0 |

Removing oil is what fixed the fit, not the reporting filter.

**A correction:** some plants joined the Acid Rain Program late. They account for up to 15% of the region's non-oil fuel use around 2000, and had no CO2 before joining. Dropping them keeps 96.5% of the region's CO2 and gives the same verdict, so the full model should use only plants that always reported.

## Recommendation

**Build the core model, with these rules fixed first:**

1. **Outcome:** non-oil CO2 from plants that always reported. Show oil separately. The claim covers non-oil plants only.
2. **Fit on all of 1997–2008**, then repeat with the start date moved to 2008 to check for an early response.
3. **Report every year**, not just averages, for 2009–2013 and 2014–2019.
4. **Judge against placebos:** call it an effect only if the region's gap stands out from the donors'. Below about 10% is inconclusive.

No more changes to the pre-2009 test. A result of "inconclusive" is a real possibility and a legitimate finding.

## Files

- `scm_retest.py`: rules, test, checks and chart
- `fetch_units.py`: data pull, saved to `data/raw/cam_emissions_monthly_by_unit_1997_2008.csv`
