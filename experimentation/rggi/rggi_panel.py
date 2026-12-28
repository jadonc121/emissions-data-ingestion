"""Build the monthly power-plant CO2 series used by the RGGI synthetic control.

Data: EPA CAMPD plant-unit monthly emissions, one CSV per year in data/raw/campd_units/.
Download missing years (needs CAM_API_KEY in .env), from the repo root:

    uv run --group experimentation python -m experimentation.rggi.rggi_panel
"""
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv

from src.config.constants import MONTH_NAMES, US_STATE_ABBREVS, US_STATE_NAMES
from src.ingestion.campd_api_ingestion import run_campd_pipeline

# Nine states in RGGI for the whole study. New Jersey left in 2012, so it is in neither group.
RGGI_STATES = ["CT", "DE", "ME", "MD", "MA", "NH", "NY", "RI", "VT"]
# Neighbors PA, VA, WV and OH are left out because generation may have shifted to them.
# California is out because it has its own carbon market.
DONOR_STATES = [
    "AL", "AR", "AZ", "CO", "FL", "GA", "IA", "IL", "IN", "KS", "KY", "LA", "MI", "MN", "MO", "MS",
    "MT", "NC", "ND", "NE", "NM", "NV", "OK", "SC", "SD", "TN", "TX", "UT", "WA", "WI", "WY",
]
YEARS = range(1997, 2020)
# Astoria (NY) renamed its three oil boilers in 2009. Without this link the old units are dropped
# as oil and the same boilers come back as new gas plants. A scan of all 40 states found no other
# renaming that changes the sample.
RENAMED = {
    "8906_31RH": "8906_30", "8906_32SH": "8906_30",
    "8906_41SH": "8906_40", "8906_42RH": "8906_40",
    "8906_51RH": "8906_50", "8906_52SH": "8906_50",
}
UNIT_DIR = Path("data/raw/campd_units")
COLUMNS = [
    "state", "facilityId", "facilityName", "unitId", "year", "month",
    "co2Mass", "heatInput", "primaryFuelInfo", "programCodeInfo",
]


def fetch_year(year: int, api_key: str, out_dir: Path = UNIT_DIR, attempts: int = 8) -> Path:
    """Download one year of unit-level monthly emissions, skipping years already saved."""
    path = out_dir / f"{year}.csv"
    if path.exists():
        return path
    for attempt in range(attempts):
        try:
            df = run_campd_pipeline(
                api_key, "emissions/apportioned/monthly", [year], states=RGGI_STATES + DONOR_STATES
            )
            part = path.with_suffix(".part")
            df[COLUMNS].to_csv(part, index=False)
            part.rename(path)  # a half-written file is never mistaken for a finished one
            print(f"{year}: {len(df):,} rows", flush=True)
            return path
        except Exception as error:  # only the type is printed: messages can contain the API key
            print(f"{year}: {type(error).__name__}, retrying", flush=True)
            time.sleep(8 * (attempt + 1))
    raise RuntimeError(f"Could not download {year}")


def _fuel_group(fuel: pd.Series) -> np.ndarray:
    fuel = fuel.fillna("").str.lower()
    tests = [fuel.str.contains("coal|coke"), fuel.str.contains("oil|diesel|petrol"), fuel.str.contains("gas")]
    return np.select(tests, ["coal", "oil", "gas"], "other")


def load_units(years=YEARS, unit_dir: Path = UNIT_DIR) -> pd.DataFrame:
    """Load unit data and label each unit's main fuel, Acid Rain status and CO2 reporting.

    Adds:
        main: main fuel by heat input over 1997-2008, so RGGI cannot change the label. Units that
            first ran after 2008 use their own later fuel.
        arp: True if the unit was ever in EPA's Acid Rain Program.
        reported: False if, in any year, over 10% of the unit's fuel use had no CO2 reported.
    """
    df = pd.concat([pd.read_csv(unit_dir / f"{y}.csv", low_memory=False) for y in years], ignore_index=True)
    df["unit"] = df.facilityId.astype(str) + "_" + df.unitId.astype(str)
    df["unit"] = df.unit.replace(RENAMED)
    df["fuel"] = _fuel_group(df.primaryFuelInfo)
    df["arp"] = df.programCodeInfo.fillna("").str.contains("ARP").groupby(df.unit).transform("max")

    def main_fuel(d):
        heat = d.groupby(["unit", "fuel"]).heatInput.sum().reset_index()
        return heat[heat.heatInput > 0].sort_values("heatInput").drop_duplicates("unit", keep="last").set_index("unit").fuel

    df["main"] = df.unit.map(main_fuel(df[df.year <= 2008])).fillna(df.unit.map(main_fuel(df))).fillna(df.fuel)

    df["no_co2_heat"] = df.heatInput.where(~(df.co2Mass > 0), 0)
    yearly = df.groupby(["unit", "year"])[["no_co2_heat", "heatInput"]].sum()
    bad = yearly[(yearly.no_co2_heat > 0.1 * yearly.heatInput) & (yearly.heatInput > 0)]
    df["reported"] = ~df.unit.isin(bad.index.get_level_values("unit"))
    return df.drop(columns="no_co2_heat")


def monthly_co2(df: pd.DataFrame) -> pd.DataFrame:
    """Sum CO2 to a month-by-state table (short tons). Months with no output count as zero."""
    wide = df.pivot_table(index=["year", "month"], columns="state", values="co2Mass", aggfunc="sum")
    wide.index = pd.PeriodIndex([f"{y}-{m:02d}" for y, m in wide.index], freq="M")
    return wide.sort_index().fillna(0)


def main_sample(df: pd.DataFrame) -> pd.DataFrame:
    """Keep the study's plants: Acid Rain Program, always reported CO2, main fuel not oil."""
    return df[df.arp & df.reported & (df.main != "oil")]


def load_covariates(raw_dir: Path = Path("data/raw")) -> dict[str, pd.DataFrame]:
    """Load month-by-state covariates for 1998-2019: weather, unemployment, gas price, permits, exports."""

    def wide(df, column):
        period = pd.PeriodIndex([f"{y}-{m:02d}" for y, m in zip(df.year, df.month)], freq="M")
        return df.assign(period=period).pivot(index="period", columns="state", values=column).loc["1998-01":"2019-12"]

    noaa = pd.read_csv(raw_dir / "noaa_dds_covariates.csv")
    noaa["state"] = noaa.state.map(dict(zip(US_STATE_NAMES, US_STATE_ABBREVS)))
    noaa["month"] = noaa.month.map({m: i + 1 for i, m in enumerate(MONTH_NAMES)})
    cooling = wide(noaa, "cooling")
    cooling = cooling.fillna(cooling.groupby(cooling.index.month).transform("mean"))  # Jan, Jun 1998 missing
    fred = pd.read_csv(raw_dir / "fred_economic_covariates.csv")
    gas = pd.read_csv(raw_dir / "eia_natural_gas_prices_monthly_by_state.csv")
    gas = gas[gas.process == "PCS"]  # commercial price; the price plants pay is not in the file
    gas = gas.assign(state=gas.duoarea.str[1:], year=gas.period.str[:4].astype(int), month=gas.period.str[5:].astype(int))
    gas = gas[gas.state.isin(US_STATE_ABBREVS)]
    return {
        "heating": wide(noaa, "heating"),
        "cooling": cooling,
        "unemployment": wide(fred, "URN"),
        "gas_price": wide(gas, "value"),
        "permits": np.log(wide(fred, "BPPRIV")),
        "exports": np.log(wide(fred, "EXPTOT")),
    }


if __name__ == "__main__":
    load_dotenv(".env")
    UNIT_DIR.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as pool:  # EPA rate-limits heavier use
        list(pool.map(lambda y: fetch_year(y, os.environ["CAM_API_KEY"]), YEARS))
    print("done")
