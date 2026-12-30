# Emissions Data Ingestion

Python pipelines that pull US state-level emissions, energy, weather, and economic data from four public sources. Each source works differently: a client library, two REST APIs, and a folder of text files that has to be searched and parsed.

> **Status:** all four pipelines work. Unit tests and a joined state-by-month table are next.

## Data sources
| Source | How it is accessed | What it provides | Module |
|---|---|---|---|
| [EPA Clean Air Markets Program Data](https://www.epa.gov/power-sector/cam-api-portal) (CAMPD) | REST API | Monthly power plant emissions by state, 1995 onward | `campd_api_ingestion.py` |
| [EIA Open Data](https://www.eia.gov/opendata/) | REST API, 5,000 rows per request | Natural gas prices, electricity generation | `eia_api_ingestion.py` |
| [NOAA Climate Prediction Center](https://ftp.cpc.ncep.noaa.gov/htdocs/products/analysis_monitoring/cdus/degree_days/archives/) | Text files, found by testing URLs and parsed with regular expressions | Monthly heating and cooling degree days by state, 1997 onward | `noaa_file_ingestion.py` |
| [FRED](https://fred.stlouisfed.org/) (St. Louis Fed) | Python client, one series per state and measure | Unemployment rate, building permits, goods exports | `fred_api_ingestion.py` |

## Design choices
- **Raw first.** The pipelines keep the data close to how the source provides it. Cleaning and joining belong in a later step, so every pull can be reproduced and every cleaning decision is visible.
- **One module per source.** Each has a single entry point (`run_*_pipeline`). Shared helpers and constants live in one place.
- **Parallel where it helps.** FRED and NOAA need hundreds of small requests, so they run in thread pools, with a pause between FRED requests to respect its rate limit. EIA and EPA return many rows per request, so they don't need it.
- **Handles messy sources.** NOAA file names changed over the years, so the pipeline builds the likely URLs, checks which ones exist, and handles the known exceptions.
- **Batches large pulls.** The EIA pipeline reads the total row count first, then splits the pull to stay under the API's limit.
- **Reproducible environment.** Python 3.13 managed with `uv` and a lock file. Notebook outputs are stripped on commit.
- **No data in git.** Files are written to `data/raw/`, which is git-ignored. Run the pipelines to recreate them.

## Repository layout
```
src/
├── config/              constants (states, months)
├── ingestion/           one module per data source + shared helper
└── utils/spark_utils/   local Spark session setup
data/raw/                pipeline output (git-ignored)
notebooks/examples/      notebook that runs all four pipelines
tests/unit/              unit tests (planned)
```

## Getting started
You need [uv](https://docs.astral.sh/uv/), plus Java 17 or later for the NOAA pipeline, which uses Spark.

```bash
git clone https://github.com/jadonc121/emissions-data-ingestion.git
cd emissions-data-ingestion
uv sync
```

FRED, EIA, and EPA each need a free API key. Put them in a `.env` file in the repo root (git-ignored):

```
FRED_API_KEY=...
EIA_API_KEY=...
CAM_API_KEY=...
```

The [example notebook](notebooks/examples/run_data_ingestion_pipelines.ipynb) runs every pipeline. To run one from a script:

```python
import os
from dotenv import load_dotenv
from src.ingestion.campd_api_ingestion import run_campd_pipeline

load_dotenv()

emissions = run_campd_pipeline(
    api_key=os.getenv("CAM_API_KEY"),
    route_path="emissions/apportioned/monthly/by-state/",
    years=[2022, 2023],
    states=["CO", "NY"],
)
```

## Known issue
The example notebook's electricity generation pull covers commercial-sector generators only (EIA sector 96), so its totals are too low. It will be switched to all sectors.

## Next steps
- [ ] Unit tests
- [ ] Correct the electricity generation pull
- [ ] Shared request handling with timeouts
- [ ] One joined table by state, year, and month

## Other branches
| Branch | Contents |
|---|---|
| [`eia-refactor`](https://github.com/jadonc121/emissions-data-ingestion/tree/eia-refactor) | An earlier, larger version of the EIA pipeline that can also explore the EIA catalog. `main` has the simpler version. |
| [`rggi-model-scoping`](https://github.com/jadonc121/emissions-data-ingestion/tree/rggi-model-scoping) | Exploratory modeling that used this data. Not maintained. |

## Skills demonstrated
API integration, data pipelines, web file parsing, parallel requests, pandas, PySpark, Python packaging (`uv`, `pyproject.toml`), documentation.
