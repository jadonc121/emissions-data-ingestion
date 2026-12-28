# Can synthetic control work for RGGI? Pre-2009 test

**Date:** 2026-12-28 · **Answer: not with the CO2 data as it stands.**

> **Update:** the retest without oil plants passed, with cautions. See [scm_retest.md](scm_retest.md).

The Regional Greenhouse Gas Initiative (RGGI) began in January 2009. If synthetic control works here, it should predict the region's emissions *before* then, when there was no policy to find. It missed by 14%, against a limit of 5%.

![Actual vs. synthetic emissions](scm_pretest.png)

## Method

Build a "synthetic region" from untreated states that tracks the RGGI region's CO2 in 1997–2005. Then predict 2006–2008 and compare with what happened.

**Data:** state-by-month CO2 from `data/raw/cam_emissions_monthly_by_state.csv`. No covariates, to test the simplest version first.

### 1. The treated series

Monthly CO2 summed over the nine states always in RGGI (CT, DE, ME, MD, MA, NH, NY, RI, VT). The cap is regional, so the region is the unit.

### 2. The 31 donor states

Selection used rules based on policy and data completeness, never on how well a state fit:

| Step | Removed | Left |
|---|---|---|
| All states | | 50 |
| In RGGI | CT, DE, ME, MD, MA, NH, NY, RI, VT | 41 |
| In and out of RGGI | NJ | 40 |
| Likely leakage neighbors | PA, VA, WV, OH | 36 |
| Own carbon cap from 2013 | CA | 35 |
| No CO2 data for 1997–2008 | AK, HI | 33 |
| Missing CO2 months | ID (7), OR (1) | **31** |

The neighbor group is a judgment call, so it is tested below.

### 3. The weights

1. Divide each series by its own 1997–2005 average and multiply by 100, so states of different sizes are comparable.
2. Find the 31 weights that make the weighted donor average closest to the RGGI region over the 108 months of 1997–2005 (smallest sum of squared monthly gaps).
3. Require every weight to be zero or more and all to sum to 1. This is the standard synthetic control rule: the result is always a mix of real states, never an extrapolation.

The computer picks the weights; none were set by hand. Most came out as zero:

| NC | IL | MI | IA | SD | MS | Other 25 |
|---|---|---|---|---|---|---|
| 46% | 19% | 13% | 12% | 6% | 4% | under 0.5% |

### 4. The test

Apply those weights to 2006–2008, which were not used in fitting. Repeat the whole process treating each donor as if it were the RGGI region, to see how large a normal miss is.

**Pass rule, set before running:** average miss within about 5%, and no worse than is typical for donors. The model never used data after 2008.

## Results

| Measure | RGGI region | Typical donor (median) |
|---|---|---|
| Average miss, 2006–2008 | **−14.0%** | 5.2% |
| Average monthly error, 2006–2008 | 14.2% | 7.4% |

- The miss is larger than for 29 of the 31 donors, and it grows: −10% in 2006, −11% in 2007, −21% in 2008.
- **The fit was already weak in 1997–2005.** The monthly error is 8.0 points, worse than for 21 of the 31 donors. Simply using the region's own average for each calendar month gives 9.3, so the synthetic region adds little beyond seasonality. This alone is a warning sign, and the pass rule should have included it.
- Later start years and dropping any one main donor give −12% to −14%. Smoothing to 12-month averages gives −6.5%, which still fails.
- Even when 2006–2008 is included in the fitting, 2008 is still missed by 11%.

**Why it matters:** run as planned, the model would have shown a 21% "RGGI effect" in 2008, before RGGI existed.

### Did the donor choice cause the failure?

No. It failed for every pool tried:

| Donor pool | States | Error, 1997–2005 | Average miss, 2006–2008 |
|---|---|---|---|
| Main test | 31 | 8.0 | −14.0 |
| Add the 4 neighbors | 35 | 7.3 | −10.4 |
| Add neighbors, NJ and CA | 37 | 6.8 | −12.1 |
| Drop 6 states nearest the region's grid (IL, IN, KY, MI, NC, TN) | 25 | 9.3 | −14.0 |
| 500 random sets of 20 donors | 20 | – | −14.9 to −11.6 (middle 95%) |

None of the 500 random pools came within 5%.

## Why it failed: oil

"Oil" means power plants that burn oil to make electricity. The state CO2 file has no fuel column, so this section uses plant-level annual data pulled from the same EPA source (CAMPD) for 2005–2009. It was used to diagnose the failure, not to run the test.

| CO2, million short tons | 2005 | 2008 | Change |
|---|---|---|---|
| RGGI region, oil-fired plants | 34.3 | 11.7 | −22.6 |
| RGGI region, everything else | 112.7 | 107.9 | −4.8 |
| Donor states, total | 1,950.4 | 1,949.7 | −0.7 |

Oil plants account for about 82% of the region's drop. Oil made up 23% of the region's CO2 in 2005 but only 1% in donor states, so no mix of donors can copy it. Rising oil prices are the likely cause, but this test does not prove that. Early response to RGGI is also possible.

## A second problem: some plants start reporting CO2 in 2009

No RGGI **state** is missing CO2 before 2009. Some **plants inside those states** are.

- Plants in EPA's Acid Rain Program reported CO2 in every year they were in it.
- Other plants reported fuel use but left CO2 blank until 2009, when many in RGGI states began reporting it.
- A state total skips the blanks, so it looks complete but covers more plants from 2009 onward.

| RGGI region CO2, million short tons | 2008 | 2009 | Change |
|---|---|---|---|
| As reported | 119.6 | 108.5 | −9% |
| Acid Rain Program plants only | 119.6 | 101.9 | −15% |

This adds 6.6 million tons in 2009 that are new *reports*, not new emissions, and would hide part of any reduction. It does not affect the test above, because nearly all pre-2009 CO2 comes from plants that always reported.

## Recommendation

**Do not build the full model yet. Fix the outcome, then rerun this same test once.**

Keep the same nine states and the same donor rules. What changes is which **plants** are counted:

1. **Keep only Acid Rain Program plants**, so every year covers the same kind of plant. They made up 94% of the region's reported CO2 in 2009. This fixes the 2009 jump but will not change the pre-2009 result.
2. **Use non-oil CO2 as the main outcome** and report oil separately. This is the change that could fix the failed test. Label plants by their pre-2009 fuel, so later switching does not move them between groups.
3. **Tighten the pass rule:** a 2006–2008 miss within 5% *and* a 1997–2005 error no worse than the typical donor's.

If it passes, build the model. If it fails, change the question.

**The cost:** excluding oil narrows the claim to "RGGI's effect on non-oil power-plant CO2." Choosing it after seeing this failure is also a judgment call, so allow one retry and disclose it. It looks promising because non-oil CO2 fell only 4% from 2005 to 2008 while donors were flat, but it is untested.

## Limits

- A pass would not rule out other 2009 changes: the recession, cheap natural gas, and a federal NOx rule.
- Raw state totals after 2008 were seen earlier in the project, though not used by the model.

## Files

- `scm_pretest.py`: test, placebos, sensitivity checks and chart
- `donor_sensitivity.py`: donor pools and pre-period fit
- `unit_checks.py`: fuel and reporting tables, pulled from EPA
