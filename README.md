# Emissions Data Ingestion: full EIA pipeline

**Branch:** `eia-refactor`. This is an earlier, larger version of the EIA pipeline, kept for reference. It explores the EIA catalog as well as pulling data. The [`main` branch](https://github.com/jadonc121/emissions-data-ingestion) has the simpler version, along with the finished FRED, NOAA, and EPA pipelines.

> **Status: incomplete work in progress.** The core functions work, but the code still needs optimization, and some docstrings and edge-case checks are marked `TODO`.

## What it does
The [EIA Open Data API](https://www.eia.gov/opendata/) organizes data as a tree of *routes* (for example, `electricity` > `retail-sales`). The module `src/ingestion/eia_api_ingestion.py` has two entry points:

- **`view_eia_data`** explores that tree. Pass a list of route IDs, or none to list the top level. It checks the route, then shows either its subroutes or the dataset's details: columns, filters, frequency, date range, and row count.
- **`get_eia_data`** pulls the data. It takes a route, the data columns, and optional filters, dates, sorting, and row limits. It checks the request against the dataset's details, splits large pulls to stay under the API's 5,000-row limit, and returns a pandas DataFrame or writes a CSV.

[`EIA_CALL_SCHEMATIC.md`](EIA_CALL_SCHEMATIC.md) maps how the functions call each other.

## Setup
Requires Python 3.13 or later, [uv](https://docs.astral.sh/uv/), and a free [EIA API key](https://www.eia.gov/opendata/register.php).

```bash
git clone --branch eia-refactor https://github.com/jadonc121/emissions-data-ingestion.git
cd emissions-data-ingestion
uv sync
```

## Usage
Run from the repo root, in a notebook or with `uv run python`.

```python
from src.ingestion.eia_api_ingestion import view_eia_data, get_eia_data

API_KEY = "your-eia-api-key"

# 1. Explore: list top-level routes, then narrow down
view_eia_data(API_KEY)
view_eia_data(API_KEY, route_ids=["electricity", "retail-sales"])

# 2. Pull data from a route
df = get_eia_data(
    api_key=API_KEY,
    route_ids=["electricity", "retail-sales"],
    data_columns=["price"],
    freq_filter="monthly",
    start_date_filter="2020-01",
)
```

The other modules on this branch are early versions. Use the ones on `main`.
