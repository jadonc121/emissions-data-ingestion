"""Pull plant-unit monthly CO2 for the retest, 1997-2008 only. Needs CAM_API_KEY in .env.

Run from the repo root: uv run --group experimentation python experimentation/pretest/fetch_units.py
"""
import os, time
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
from dotenv import load_dotenv
from src.ingestion.campd_api_ingestion import run_campd_pipeline

load_dotenv(".env")
OUT = "data/raw/cam_emissions_monthly_by_unit_1997_2008.csv"
RGGI = "CT DE ME MD MA NH NY RI VT".split()
DONORS = "AL AR AZ CO FL GA IA IL IN KS KY LA MI MN MO MS MT NC ND NE NM NV OK SC SD TN TX UT WA WI WY".split()
COLS = ["state", "facilityId", "facilityName", "unitId", "year", "month", "co2Mass", "heatInput", "primaryFuelInfo", "programCodeInfo"]


def get(year):
    for k in range(6):
        try:
            d = run_campd_pipeline(os.getenv("CAM_API_KEY"), "emissions/apportioned/monthly", [year], states=RGGI + DONORS)
            print(year, len(d), flush=True)
            return d[COLS]
        except Exception as e:
            print(year, "retry", type(e).__name__, str(e)[:120], flush=True); time.sleep(8 * (k + 1))
    raise RuntimeError(year)


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as ex:
        pd.concat(ex.map(get, range(1997, 2009))).to_csv(OUT, index=False)
    print("saved", OUT)
