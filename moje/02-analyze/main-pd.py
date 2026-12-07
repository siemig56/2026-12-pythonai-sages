from pathlib import Path

import pandas as pd


DATA_URL = "https://python3.info/_static/phones-pl.csv"
LOCAL_DATA = Path(__file__).with_name("phones-pl.csv")

if LOCAL_DATA.exists():
    phones = pd.read_csv(LOCAL_DATA)
else:
    phones = pd.read_csv(DATA_URL)

phones["datetime"] = pd.to_datetime(phones["datetime"], format="%Y-%m-%d %H:%M")

calls = phones.loc[phones["item"].str.lower() == "call"].copy()
calls["calendar_month"] = calls["datetime"].dt.to_period("M")

totals = calls.groupby("calendar_month", sort=True)["duration"].sum()

for month, duration in totals.items():
    if float(duration).is_integer():
        formatted_duration = str(int(duration))
    else:
        formatted_duration = f"{duration:g}"
    print(f"{month}: {formatted_duration}")
