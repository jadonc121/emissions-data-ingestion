"""Why the pre-test missed: plant-level CO2 by fuel, and which plants report CO2.

Pulls 2005-2009 annual unit data from EPA CAMPD (needs CAM_API_KEY in .env).
Run from the repo root: uv run --group experimentation python experimentation/pretest/unit_checks.py
"""
import os, time
import numpy as np, pandas as pd, requests
from dotenv import load_dotenv

load_dotenv(".env")
URL = "https://api.epa.gov/easey/streaming-services/emissions/apportioned/annual"
RGGI = "CT DE ME MD MA NH NY RI VT".split()
NOT_DONORS = RGGI + "NJ PA VA WV OH CA HI AK DC PR ID OR".split()


def get(year, tries=5):
    for _ in range(tries):
        r = requests.get(URL, params={"api_key": os.getenv("CAM_API_KEY"), "year": str(year)}, timeout=60)
        if r.status_code == 200:
            return pd.DataFrame(r.json())
        time.sleep(6)
    raise RuntimeError(f"{year}: HTTP {r.status_code}")


u = pd.concat([get(y) for y in range(2005, 2010)])
u["group"] = np.select([u.stateCode.isin(RGGI), ~u.stateCode.isin(NOT_DONORS)], ["RGGI", "Donors"], "")
u = u[u.group != ""]
f = u.primaryFuelInfo.fillna("").str.lower()
u["fuel"] = np.select([f.str.contains("coal|coke"), f.str.contains("oil|diesel|petrol"), f.str.contains("gas")], ["coal", "oil", "gas"], "other")
u["arp"] = np.where(u.programCodeInfo.fillna("").str.contains("ARP"), "Acid Rain plants", "Other plants")
u["silent"] = u.heatInput.where(~(u.co2Mass > 0), 0)

print("CO2 by fuel, million short tons")
print((u.pivot_table(index=["group", "fuel"], columns="year", values="co2Mass", aggfunc="sum", margins=False) / 1e6).round(1).to_string())
g = u.groupby(["group", "arp", "year"])[["co2Mass", "silent", "heatInput"]].sum()
print("\nCO2, million short tons\n", (g.co2Mass / 1e6).unstack().round(1).to_string())
print("\n% of fuel use with no CO2 reported\n", (100 * g.silent / g.heatInput).unstack().round(1).to_string())
