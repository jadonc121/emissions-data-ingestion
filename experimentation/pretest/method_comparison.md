# Comparing methods before 2009, and the 2008 drop

**Question:** do covariates improve the synthetic control, and would a simple time series model do as well?

**Answer:** covariates change the weights but not the accuracy. A time series model does about as well, but depends more on the fitting years. Every version misses a drop in 2008. Two coal plant closures explain roughly half of that miss, and their known causes are not RGGI.

This is exploratory. It does not change the verdict in [scm_retest.md](scm_retest.md), and no emissions after 2008 were used.

![Actual CO2 against both counterfactuals](method_comparison.png)

## Setup

- **Outcome:** monthly CO2 from non-oil plants that always reported CO2, summed over the nine RGGI states (EPA CAMPD). Indexed so the 1998–2005 average = 100.
- **Fit on** 1998–2005 (weather data starts in 1998). **Checked on** 2006–2008.
- **Miss** = actual minus predicted, in index points. Negative means actual CO2 was below the prediction.
- **Donors:** the same 31 states as the retest.
- **Covariates:** heating and cooling degree days (NOAA); unemployment, building permits, exports (FRED); commercial gas price (EIA); coal share of CO2 (EPA). Regional values are averages weighted by each state's CO2.

## Methods

**1. Synthetic control, CO2 only.** A weighted mix of donor states that best tracks the region's CO2. Weights are zero or more and sum to 1.

**2. Synthetic control + covariates.** Same, but the mix must also resemble the region on the covariates. How much they count was set by fitting 1998–2002 and scoring 2003–2005.

**3. Time series + covariates.** A linear regression on the region's own history, with no donor states:

`CO2 = month effects + linear trend + heating + cooling + unemployment + gas price + error`

It is fit by ordinary least squares, then predicts 2006–2008 from the actual covariate values in those years. This is often called an interrupted time series design.

Why this type:
- **Easy to explain.** Each term is a known driver of power demand or fuel choice.
- **Suited to the data.** With 96 months to fit on, a flexible model could easily overfit.
- **Month effects** handle the strong seasonal pattern directly.
- **Why not ARIMA as the main model?** It leans on recent CO2 values, which fade in a forecast several years long. I ran versions with autocorrelation as a check (below).

## Results

| Method | Fit error | Average miss | Typical monthly miss | 2006 | 2007 | 2008 |
|---|---|---|---|---|---|---|
| Synthetic control, CO2 only | 5.7 | +1.8 | 6.8 | +6.4 | +5.5 | −6.5 |
| Synthetic control + covariates | 6.8 | +0.8 | 7.4 | +5.8 | +5.8 | −9.2 |
| Time series + covariates | 5.8 | +1.6 | 6.6 | +4.8 | +6.4 | −6.5 |
| Time series, no unemployment | 5.9 | −0.3 | 5.4 | +3.0 | +3.5 | −7.6 |

Average misses look small partly because the years cancel out. Read the yearly columns.

**Covariates in the synthetic control**
- North Carolina fell from 21% to under 3% of the mix. Oklahoma rose from 12% to 43%, because the region burns less coal than most donors.
- Accuracy did not improve. Very different weights giving similar yearly misses is a useful robustness result.

**Time series**
- **Sensitive to the fitting years.** Six different windows gave average misses from −6.3 to +6.4. Without unemployment: −5.5 to +2.3.
- **Unemployment has the wrong sign.** The model says higher unemployment raises CO2. Regional unemployment jumped from 5.0% to 7.9% in 2009, which would push the prediction up and create a false RGGI effect. It should be left out.
- **Errors are autocorrelated** (0.35 from one month to the next). Adding AR(1) errors raised the average miss to +6.7 and made the unemployment problem worse. A seasonal ARIMA with the same covariates gave −0.9, with 2008 at −8.4.
- **On the 31 donors**, the average miss was −4.5 (median −1.6), against −0.4 (median −0.7) for synthetic control. A few states drive much of that.

## When was RGGI approved, and when did it start?

| Date | Event |
|---|---|
| Dec 20, 2005 | Governors of CT, DE, ME, NH, NJ, NY and VT sign the agreement |
| Aug 2006 | Model rule published for states to copy |
| 2006 | VT law (Act 123; month not confirmed) |
| Jan – Apr 2007 | MA (Jan 18), RI (early 2007) and MD (Apr 20) join |
| Jun 18, 2007 | ME law signed |
| Jun 27, 2007 | RI law enacted |
| Jul 1, 2007 | CT law takes effect |
| Jun 2008 | NH law (in effect Jun 11); DE law approved Jun 30 |
| 2008 | NY rule (month not confirmed) |
| Sep 25, 2008 | First auction, $3.07 a ton: CT, ME, MD, MA, RI, VT |
| Dec 17, 2008 | Second auction |
| **Jan 1, 2009** | **Plants must start covering their emissions** |

So power companies had about three years' notice.

## Did states cut early because they knew it was coming?

Possible, but it is probably not the main reason for the 2008 drop.

**For anticipation**
- The policy was public from December 2005, and the gap turns negative in early 2008.
- The model rule let states reward cuts made in 2006–2008 with extra allowances.
- RGGI's own review says expected carbon costs may have played a part in some coal closures.

**Against it as the main cause**
- **Little to gain from running less in 2008.** Tons emitted before 2009 needed no allowances.
- **The cap was loose.** It was 188M tons for ten states, against roughly 134M emitted in 2008. It was also regional, so no state had its own limit to stay under.
- **No sign of early cuts in 2006–2007.** Actual CO2 was above the prediction in both years.
- **Two closures matter most.** Lovett and Russell, both coal plants in New York, account for 25% of the region's 2007–2008 drop (2.4M of 9.6M tons). Without them the 2008 synthetic control miss shrinks from −6.5 to −3.5.
  - Lovett closed in April 2008 under a 2003 pollution settlement with New York State, signed before RGGI existed.
  - Russell closed in early 2008; a settlement with the state was announced that February.
  - Plant closures were not eligible for the early-cut allowances.

The other half of the miss is unexplained. Candidates are high 2008 fuel prices, the start of the recession, a milder summer, and some anticipation. This data cannot separate them.

## What this means for the design

1. **Fit on data through 2005, not 2008.** This changes the retest note, which suggested 2008. The agreement was signed in December 2005, so stopping there keeps anticipation out of the weights. Fitting through 2008 becomes a check.
2. **2006–2008 is not a perfectly clean test period.** The policy was already announced, so call it an announcement period.
3. **Report the effect from January 2009, and again from January 2008.** If the conclusion depends on the choice, say so.
4. **Show results with and without Lovett and Russell.**

## Recommendation

- **Main:** synthetic control, CO2 only. Nothing clearly beat it, and it has a comparison group.
- **Robustness:** synthetic control + covariates.
- **Comparison:** time series with weather and gas price, without unemployment. This version was chosen after seeing these results, so its lower error is not independent evidence that it is better.

## Sources and code

- Dates: [RGGI state statutes](https://www.rggi.org/program-overview-and-design/state-regulations), [second amendment (MD)](https://www.rggi.org/sites/default/files/Uploads/Design-Archive/MOU/MOU_Second_Amendment_4_20_07.pdf), [ME law](https://www.mainelegislature.org/legis/bills/bills_123rd/chapters/PUBLIC317.asp), [RI law](http://webserver.rilegislature.gov/PublicLaws/law07/law07119.htm), [CT statute](https://www.cga.ct.gov/current/pub/chap_446c.htm), [NH statute](https://gc.nh.gov/rsa/html/X/125-O/125-O-mrg.htm), [DE law](https://delcode.delaware.gov/sessionlaws/ga144/chp262.shtml), [VT statute](https://legislature.vermont.gov/statutes/section/30/005/00255), [first auction](https://mde.maryland.gov/programs/pressroom/Pages/1142.aspx)
- Early-cut allowances: [model rule, section XX-5.3(c)](https://www.rggi.org/sites/default/files/Uploads/Design-Archive/Model-Rule/2008-Consistency-Update/Model_Rule_12_31_08.pdf)
- Closures and causes: [RGGI review of 2005–2009](https://rggi.org/sites/default/files/Uploads/Design-Archive/2012-Review/2010-11-12/Retrospective_Analysis_Draft_White_Paper.pdf). For [Lovett](https://www.sec.gov/Archives/edgar/data/0001010775/000119312509039915/d10k.htm) and [Russell](https://www.gem.wiki/Russell_power_station) I read search extracts, not the full documents.
- Code: `compare_methods.py` (main comparison), `extra_checks.py` (autocorrelation, no-unemployment model, plant closures, chart). Run commands are at the top of each file.
