import csv
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen


DATA_URL = "https://python3.info/_static/phones-pl.csv"
LOCAL_DATA = Path(__file__).with_name("phones-pl.csv")


def read_rows():
    if LOCAL_DATA.exists():
        source = LOCAL_DATA.open("r", encoding="utf-8", newline="")
        with source:
            yield from csv.DictReader(source)
        return

    with urlopen(DATA_URL, timeout=30) as response:
        text = response.read().decode("utf-8")
    yield from csv.DictReader(text.splitlines())


def format_duration(value):
    if value == value.to_integral():
        return str(value.quantize(Decimal("1")))
    return format(value.normalize(), "f")


totals = defaultdict(Decimal)

for row in read_rows():
    if row["item"].strip().lower() != "call":
        continue

    action_date = datetime.strptime(row["datetime"].strip(), "%Y-%m-%d %H:%M")
    totals[action_date.strftime("%Y-%m")] += Decimal(row["duration"].strip())

for month in sorted(totals):
    print(f"{month}: {format_duration(totals[month])}")