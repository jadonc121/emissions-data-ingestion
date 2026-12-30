# Emissions Data Ingestion: RGGI model scoping

**Branch:** `rggi-model-scoping`. This branch holds exploratory models that used this repo's data to study the Regional Greenhouse Gas Initiative (RGGI), a cap on power plant CO2 in northeastern states that began in 2009. It is kept for reference and is not maintained.

**The data pipelines are on the [`main` branch](https://github.com/jadonc121/emissions-data-ingestion).**

## What was tested
Whether RGGI was a workable question for causal inference, using synthetic control and difference-in-differences.

**Outcome: inconclusive.** Emissions in RGGI states fell more than in comparable states, but the recession, cheap natural gas, and another pollution rule overlapped with the policy, so its effect could not be separated.

These were one-off runs written by Claude (an AI assistant) at the repo owner's direction. They are not finished models.

## Where to look
Start with [`experimentation/README.md`](experimentation/README.md). It links each step's results and explains how to run the code.
