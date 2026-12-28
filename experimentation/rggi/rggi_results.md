# Did RGGI lower power-plant CO2? Results

**Answer: inconclusive under the rules set in advance.** After 2009, CO2 in the RGGI states fell well below the estimate of what would have happened without RGGI. But three states without the policy fell at least as far below theirs in 2009–2013. A fairer check added later (nine-state groups, below) makes the drop look more unusual, mainly in 2014–2019. Neither shows that RGGI was the cause.

![Actual vs synthetic, and gaps for all states](rggi_chart.png)

## Terms

- **Counterfactual:** what the RGGI states' emissions would have been without RGGI. Nobody can observe this.
- **Synthetic control:** our estimate of the counterfactual. It is a weighted mix of states without RGGI that tracked the RGGI states' emissions in 1997–2005.
- **Donor states:** the 31 states without RGGI that the mix can draw from.
- **Point:** 1% of the RGGI states' average emissions in 1997–2005.
- **Gap:** actual emissions minus the synthetic control's emissions, in points. At the end of 2019 actual was about 49 and synthetic about 75, so the gap was about −25 after rounding. Negative means actual was lower.
- **Placebo:** the same method applied to states that never had the policy. Their true RGGI effect is zero, so any gap comes from something else.

## Why a negative gap is not enough

A negative gap is what we would expect if RGGI worked. But the gap contains RGGI's effect **plus the synthetic control's own error**. The placebos show how large that error can get:

| 2009–2013 | Average gap |
|---|---|
| Nevada (no RGGI) | −35 |
| Tennessee (no RGGI) | −27 |
| South Carolina (no RGGI) | −18 |
| **RGGI states** | **−17** |

These errors appear mostly **after** the fitting years. In 1997–2005 the synthetic controls track well. They drift later because each state has its own plant closures, new plants and fuel changes.

## Method in brief

- **Treated unit:** the nine states in RGGI throughout (CT, DE, ME, MD, MA, NH, NY, RI, VT), added together.
- **Outcome:** monthly CO2 from non-oil Acid Rain Program plants that always reported CO2 (EPA CAMPD).
- **Synthetic region:** the mix of 31 donor states that best tracked the region in 1997–2005. The agreement was signed in December 2005, so the fit stops there.
- **Placebo test:** repeat the method on each donor as if it had joined RGGI. A real effect should stand out from these.
- **Scale:** 100 points is about 98M tons a year.

The pass rules were written into `rggi.py` before any post-2008 plant data was opened.

## Result

| Rule (all four needed) | 2009–2013 | 2014–2019 |
|---|---|---|
| 1. Average gap of −10 or lower | **−17.2** ✓ | **−24.4** ✓ |
| 2. At most 10% of units have a gap this large | 22% ✗ | 16% ✗ |
| 3. Same, adjusted for how well each unit fit before | 6% ✓ | 3% ✓ |
| 4. Holds in all four checks | ✗ | ✗ |
| **Verdict** | **Inconclusive** | **Inconclusive** |

The gaps equal about 17M and 24M tons a year. In 2009–2013, six donors had gaps at least as large: NV, TN and SC below their match; AR, NE and AZ above.

**Weights:** IL 35%, NC 18%, WY 17%, OK 11%, MS 6%, WA 4%, TN 4%, SD 3%, NV 2%, IA 1%.

## Checks

| Check | 2009–2013 gap | Units as large | 2014–2019 gap | Units as large |
|---|---|---|---|---|
| Main model | −17.2 | 22% | −24.4 | 16% |
| Count from January 2008 | −15.3 | 22% | same as main | |
| Fit through 2007, count from January 2008 | −19.0 | 9% | −26.0 | 6% |
| Fit through 2008 | −19.5 | 12% | −25.9 | 6% |
| Without the Lovett and Russell plants | −14.5 | 28% | −22.4 | 16% |
| *Synthetic control + covariates* | −20.0 | 9% | −22.0 | 16% |
| *Time series + weather, gas price* | −31.3 | 22% | −60.2 | 25% |

The last two are comparison methods and do not count toward the rules.

- **The direction is steady.** Every version is negative. Dropping any main donor gives −13.6 to −19.0 for 2009–2013, and 300 random donor pools give −11 to −22.
- **The strength of evidence is not.** The share of units with gaps as large ranges from 9% to 28% in 2009–2013, on both sides of the 10% line.
- **The time series model failed here.** With no policy at all, 1 in 10 donors missed by more than 57 points. It extends the pre-2009 trend for years, so its larger gap should not be used.

**Counting only negative gaps.** The rules counted large gaps in either direction. Counting only negative ones gives 12.5% of units in 2009–2013 and 9.4% in 2014–2019, against a limit of 10%. So the later period is borderline. The rule was not changed after seeing this.

## Comparison: difference-in-differences (DID)

**DID** compares two changes: how much the RGGI states' emissions changed from 1997–2005 to after 2009, minus how much the donor states' changed. It uses a plain average of all 31 donors, with no fitted weights. It assumes both groups would have moved in parallel without the policy.

![DID against synthetic control](did_chart.png)

| | Synthetic control | DID |
|---|---|---|
| Average gap, 2009–2013 | −17.2 | −15.8 |
| Average gap, 2014–2019 | −24.4 | −26.3 |
| Error in 1997–2005 (lower is better) | 5.6 | 7.0 |
| Units with a gap this large, 2009–2013 | 22% | 22% |
| Units with a gap this large, 2014–2019 | 16% | 16% |
| Range 90% of single-state placebos stay within, 2009–2013 | ±21 | ±24 |

- **Same answer.** DID is also inconclusive under the same rules. Counting large donors more, or using 1997–2008 as the before period, moves it by under 1 point. Without Lovett and Russell it is −12.7 and −24.0.
- **Parallel trends looks reasonable.** In 1997–2005 the gap drifted by only −0.05 points a year (a typical donor: 1.5). A fake policy starting in 2006 gives +3.8, which 75% of units match or exceed. Passing does not prove the trends would have stayed parallel after 2009.
- **Synthetic control is slightly better.** It fits the early years more closely and its placebos are a little less noisy.

## A fairer placebo: nine-state groups

**The problem.** RGGI is nine states added together, but the placebos above are single states. One plant closing can swing a single state; in a nine-state total such swings partly cancel. Single states therefore overstate the noise. This is a flaw in the original design, noticed after seeing the results.

**The check.** Add nine neighboring donor states together, treat the total as if it had joined RGGI, and repeat for 29 such groups.

| Neighboring nine-state groups | Synthetic control | DID |
|---|---|---|
| Largest drop of any group, 2009–2013 | −10.6 (RGGI: −17.2) | −8.7 (RGGI: −15.8) |
| Largest drop of any group, 2014–2019 | −12.8 (RGGI: −24.4) | −15.8 (RGGI: −26.3) |
| Units with a gap this large, both periods | 1 of 30 (RGGI itself) | 1 of 30 (RGGI itself) |
| Same, adjusted for fit, 2009–2013 | 5 of 30 | 4 of 30 |
| Same, adjusted for fit, 2014–2019 | 2 of 30 | 1 of 30 |

**How to read it.** No group fell as far as the RGGI states, so the drop looks unusual for a region this size. The evidence is firmer for 2014–2019. In 2009–2013 it weakens once adjusted for fit, because the RGGI states were matched less closely than most groups.

**Why it does not replace the verdict:**
- It was added after seeing the results.
- The groups overlap heavily. At most three share no states, so "1 of 30" overstates the evidence.
- It says the drop was unusual, not why.

## What drove the gap

Coal. The region's coal CO2 fell from 69M tons in 2008 to 7M in 2019, while gas rose from 31M to 39M. The gap for coal plants alone was −33 points in 2009–2013 and −47 in 2014–2019, with 6% of units as large. This was not one of the pre-set tests, so treat it as a lead, not a finding.

Coal decline fits a carbon price, but also cheap shale gas nearby, the recession, and the CAIR pollution rule. This design cannot separate them. So **even a pass would not have shown that RGGI was the cause.**

## What can be claimed

- **Yes:** "Non-oil CO2 in RGGI states ended up 17 to 24 points below a synthetic comparison."
- **Yes, with the caveats above:** "No group of nine neighboring donor states fell as far, and DID gives a similar gap."
- **No:** "RGGI cut emissions by 17 to 24%."
- **No:** "RGGI did not work." Inconclusive is not evidence of no effect.

## Limits

- **Oil plants are excluded.** Their CO2 also fell, from 34M tons in 2005 to 4M in 2019, mostly before 2009.
- **Plants that began reporting CO2 late are excluded.** They burn 11–19% of the region's non-oil fuel in most years, against under 2% in donors.
- **Neighbors are not tested.** Generation may have moved to PA, OH, VA and WV, which would make the gap overstate the total cut.
- **One data fix, made before running the model.** Astoria (NY) renamed three oil boilers in 2009, which made them look like new gas plants. They keep their original oil label. A scan of all 40 states found no other case that changes the sample.
- **Biomass:** one New Hampshire wood plant (from 2014) counts in the total although it is a small share.

## Files

- `rggi_panel.py`: download, cleaning, plant selection
- `scm.py`: weights and placebo tests (tested in `../tests/test_scm.py`)
- `rggi.py`: rules, main model, checks
- `rggi_comparison.py`: covariate and time series versions
- `rggi_did.py`: DID, trend tests, nine-state placebos
- `rggi_chart.py`, `did_chart.py`: charts. Earlier steps: [pretest](../pretest/scm_pretest.md), [retest](../pretest/scm_retest.md), [method comparison](../pretest/method_comparison.md)
