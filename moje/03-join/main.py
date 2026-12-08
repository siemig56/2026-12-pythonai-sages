import csv
import re
import unicodedata
from difflib import SequenceMatcher
from io import StringIO
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd


GDP_URL = "https://en.wikipedia.org/wiki/List_of_countries_by_GDP_(nominal)"
POPULATION_URL = (
    "https://en.wikipedia.org/wiki/"
    "List_of_countries_and_dependencies_by_population"
)
OUTPUT_FILE = Path(__file__).with_name("gdp_per_capita.csv")


COUNTRY_GROUPS = (
    ("United States", "United States of America", "US"),
    ("Russia", "Russian Federation"),
    ("Türkiye", "Turkey"),
    ("Czechia", "Czech Republic"),
    ("South Korea", "Korea, South", "Republic of Korea"),
    ("North Korea", "Korea, North", "Democratic People's Republic of Korea"),
    ("Iran", "Iran, Islamic Republic of"),
    ("Syria", "Syrian Arab Republic"),
    ("Vietnam", "Viet Nam"),
    ("Laos", "Lao People's Democratic Republic"),
    ("Tanzania", "United Republic of Tanzania"),
    ("Moldova", "Republic of Moldova"),
    ("Bolivia", "Bolivia (Plurinational State of)"),
    ("Venezuela", "Venezuela (Bolivarian Republic of)"),
    ("Ivory Coast", "Côte d'Ivoire", "Cote d'Ivoire"),
    ("Cabo Verde", "Cape Verde"),
    ("Gambia", "The Gambia"),
    ("Brunei", "Brunei Darussalam"),
    ("Bahamas", "The Bahamas"),
    ("Palestine", "State of Palestine"),
    ("Micronesia", "Federated States of Micronesia"),
    ("DR Congo", "Democratic Republic of the Congo"),
    ("Republic of the Congo", "Congo"),
    ("Hong Kong", "Hong Kong (China)"),
    ("Macau", "Macao", "Macau (China)", "Macao (China)"),
    ("Puerto Rico", "Puerto Rico (US)"),
    ("Aruba", "Aruba (Netherlands)"),
)


def normalize_country(value):
    value = re.sub(r"\[[^\]]*\]", "", str(value)).strip()
    value = unicodedata.normalize("NFKD", value)
    value = "".join(char for char in value if not unicodedata.combining(char))
    value = value.casefold().replace("&", " and ")
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return " ".join(value.split())


COUNTRY_ALIASES = {}
for group in COUNTRY_GROUPS:
    canonical = normalize_country(group[0])
    for country in group:
        COUNTRY_ALIASES[normalize_country(country)] = canonical


def country_key(value):
    normalized = normalize_country(value)
    return COUNTRY_ALIASES.get(normalized, normalized)


def fetch_tables(url):
    request = Request(
        url,
        headers={"User-Agent": "GDP-per-capita-script/1.0 (educational use)"},
    )
    with urlopen(request, timeout=30) as response:
        html = response.read().decode("utf-8", errors="replace")
    return pd.read_html(StringIO(html), flavor="lxml", displayed_only=False)


def column_label(column):
    parts = column if isinstance(column, tuple) else (column,)
    return " ".join(
        str(part)
        for part in parts
        if not pd.isna(part) and not str(part).startswith("Unnamed:")
    ).strip()


def find_country_column(frame):
    candidates = []
    for column in frame.columns:
        label = column_label(column).casefold()
        if any(
            word in label
            for word in ("country", "territory", "economy", "location")
        ):
            candidates.append(column)
    return candidates[0] if candidates else None


def parse_number(value):
    if pd.isna(value):
        return None
    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip()
    text = re.sub(r"\[[^\]]*\]", "", text)
    text = text.replace("\u2212", "-").replace("\u2013", "-").replace("\u2014", "-")
    if not text or text in {"-", "—", "–", "n/a", "N/A"}:
        return None

    negative = text.startswith("(") and text.endswith(")")
    text = text.strip("()")
    text = re.sub(r"(?i)(US\$|USD|US\s*\$|\$)", "", text)
    text = re.sub(r"[^0-9.,+\-]", "", text)
    if not text:
        return None

    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        if re.fullmatch(r"[+-]?\d{1,3}(,\d{3})+", text):
            text = text.replace(",", "")
        else:
            text = text.replace(",", ".")
    elif text.count(".") > 1:
        groups = text.split(".")
        if all(len(group) == 3 for group in groups[1:]):
            text = "".join(groups)
        else:
            text = "".join(groups[:-1]) + "." + groups[-1]

    try:
        number = float(text)
    except ValueError:
        return None
    return -number if negative else number


def parse_year(value):
    if pd.isna(value):
        return None
    match = re.search(r"(?<!\d)(?:19|20|21)\d{2}(?!\d)", str(value))
    return int(match.group()) if match else None


def select_column(frame, purpose):
    columns = list(frame.columns)
    scored = []
    for position, column in enumerate(columns):
        label = column_label(column).casefold()
        if purpose == "population":
            score = 50 if "population" in label else 0
            if "%" in label or "percent" in label or "share" in label:
                score -= 100
        else:
            score = 50 if "imf" in label else 0
            if "gdp" in label or "nominal" in label or "estimate" in label:
                score += 20

        if any(word in label for word in ("year", "date", "rank", "per capita")):
            score -= 100

        numeric_samples = sum(
            parse_number(value) is not None
            for value in frame[column].head(30)
        )
        score += numeric_samples
        if purpose == "gdp" and score > 0:
            score -= position / 1000
        if score > 0:
            scored.append((score, column))

    return max(scored, default=(None, None), key=lambda item: item[0])[1]


def find_year_column(frame, data_column):
    data_label = column_label(data_column).casefold()
    candidates = []
    for position, column in enumerate(frame.columns):
        if column == data_column:
            continue
        label = column_label(column).casefold()
        if "year" not in label and "date" not in label:
            continue
        score = 10 if ("imf" in label) == ("imf" in data_label) else 0
        score += sum(parse_year(value) is not None for value in frame[column].head(30))
        candidates.append((score, column))
    return max(candidates, default=(None, None), key=lambda item: item[0])[1]


def find_source_table(tables, purpose):
    matches = []
    for frame in tables:
        country_column = find_country_column(frame)
        if country_column is None:
            continue
        data_column = select_column(frame, purpose)
        if data_column is None:
            continue
        label = column_label(data_column).casefold()
        score = sum(parse_number(value) is not None for value in frame[data_column].head(30))
        if purpose == "gdp" and "imf" in label:
            score += 100
        matches.append((score, frame, country_column, data_column))

    if not matches:
        raise ValueError(f"Nie znaleziono tabeli z kolumnami kraju i danych: {purpose}.")
    _, frame, country_column, data_column = max(matches, key=lambda match: match[0])
    return frame, country_column, data_column


def gdp_scale(label, default=1_000_000):
    label = label.casefold()
    if "trillion" in label or re.search(r"\btn\b", label):
        return 1_000_000_000_000
    if "billion" in label or re.search(r"\bbn\b", label):
        return 1_000_000_000
    if "million" in label or re.search(r"\bmn\b", label):
        return 1_000_000
    if "thousand" in label:
        return 1_000
    return default


def country_records(frame, country_column, value_column, scale=1):
    year_column = find_year_column(frame, value_column)
    records = {}
    for _, row in frame.iterrows():
        country = str(row[country_column]).strip()
        key = country_key(country)
        value = parse_number(row[value_column])
        if not key or value is None or value <= 0:
            continue
        year = (
            parse_year(row[year_column])
            if year_column is not None
            else parse_year(column_label(value_column))
        )
        record = (country, value * scale, year)
        if key not in records or (year or 0) > (records[key][2] or 0):
            records[key] = record
    return records


def match_population(gdp_key, population_records):
    if gdp_key in population_records:
        return gdp_key

    candidates = sorted(
        (
            SequenceMatcher(None, gdp_key, population_key).ratio(),
            population_key,
        )
        for population_key in population_records
    )
    if not candidates or candidates[-1][0] < 0.92:
        return None
    if len(candidates) > 1 and candidates[-1][0] - candidates[-2][0] < 0.04:
        return None
    return candidates[-1][1]


def create_report():
    gdp_tables = fetch_tables(GDP_URL)
    population_tables = fetch_tables(POPULATION_URL)

    gdp_frame, gdp_country, gdp_column = find_source_table(gdp_tables, "gdp")
    population_frame, population_country, population_column = find_source_table(
        population_tables, "population"
    )

    gdp = country_records(
        gdp_frame,
        gdp_country,
        gdp_column,
        scale=gdp_scale(column_label(gdp_column)),
    )
    population = country_records(
        population_frame, population_country, population_column
    )

    rows = []
    unmatched = []
    year_mismatches = []
    for key, (country, gdp_value, gdp_year) in gdp.items():
        if key == "world":
            continue
        population_key = match_population(key, population)
        if population_key is None:
            unmatched.append(country)
            continue
        population_name, population_value, population_year = population[population_key]
        if population_value <= 0:
            continue
        if gdp_year and population_year and gdp_year != population_year:
            year_mismatches.append((country, gdp_year, population_year))
        rows.append(
            {
                "country": population_name,
                "gdp": round(gdp_value, 2),
                "population": int(population_value),
                "percapita": round(gdp_value / population_value, 2),
            }
        )

    rows.sort(key=lambda row: row["percapita"], reverse=True)
    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(
            csv_file, fieldnames=("country", "gdp", "population", "percapita")
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"Zapisano {len(rows)} krajów do: {OUTPUT_FILE}")
    if unmatched:
        print(
            f"Pominięto {len(unmatched)} pozycji bez dopasowania nazwy "
            f"(np. {', '.join(unmatched[:5])})."
        )
    if year_mismatches:
        examples = ", ".join(
            f"{country} ({gdp_year}/{population_year})"
            for country, gdp_year, population_year in year_mismatches[:5]
        )
        print(
            f"Uwaga: lata danych różnią się dla {len(year_mismatches)} krajów; "
            f"przykłady: {examples}."
        )


if __name__ == "__main__":
    create_report()