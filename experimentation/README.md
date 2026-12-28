# Experimentation

One-off exploratory runs, written and run by Claude (an AI assistant) at the repo owner's direction. **These are not the project's official models.** They tested whether the Regional Greenhouse Gas Initiative (RGGI) was a workable causal question.

**Outcome:** power-plant CO2 in RGGI states fell 16 to 26 points below what comparable states suggest (100 = the 1997–2005 average). Under rules set in advance, the result is **inconclusive**. The recession, cheap gas and another pollution rule overlapped with RGGI, so its effect cannot be separated.

## Read in this order

| Step | Question | Answer |
|---|---|---|
| [1. Pretest](pretest/scm_pretest.md) | Can a synthetic control predict CO2 before the policy? | No: oil plants broke the match |
| [2. Retest](pretest/scm_retest.md) | Does it work without oil plants? | Yes, but not comfortably |
| [3. Method comparison](pretest/method_comparison.md) | Do covariates or a time series model do better? Did states act early? | No clear winner; early action is probably not the main cause of the 2008 drop |
| [4. Results](rggi/rggi_results.md) | Did CO2 fall more than in comparable states? | Inconclusive; difference-in-differences agrees |

## Layout

- `pretest/`: checks using data before 2009 only
- `rggi/`: the full synthetic control, difference-in-differences, placebo tests and charts
- `tests/`: tests for the synthetic control code

## Running it

Run from the repo root. The extra packages are in an optional dependency group.

```bash
uv sync --group experimentation
uv run --group experimentation python -m experimentation.rggi.rggi_panel        # download EPA data (needs CAM_API_KEY in .env)
uv run --group experimentation python -m experimentation.rggi.rggi              # main model
uv run --group experimentation python -m experimentation.rggi.rggi_comparison   # covariates, time series
uv run --group experimentation python -m experimentation.rggi.rggi_did          # difference-in-differences
uv run --group experimentation pytest experimentation
```

Data files are not in git. The comparison models also need the FRED, NOAA and EIA files made by `src/ingestion/`.
