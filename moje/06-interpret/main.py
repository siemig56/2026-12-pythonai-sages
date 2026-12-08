import csv
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable, Iterator
from urllib.request import urlopen


DATA_URL = "https://python3.info/_static/cars.csv"
LOCAL_DATA = Path(__file__).with_name("cars.csv")


def read_rows() -> Iterator[dict[str, str]]:
    """
    Read car records from the local cache or download them from DATA_URL.

    Returns:
        An iterator of dictionaries representing CSV records.

    Raises:
        OSError: If the local file cannot be read.
        URLError: If the remote file cannot be downloaded.
    """
    if LOCAL_DATA.exists():
        with LOCAL_DATA.open("r", encoding="utf-8-sig", newline="") as source:
            yield from csv.DictReader(source)
        return

    with urlopen(DATA_URL, timeout=30) as response:
        text = response.read().decode("utf-8-sig")

    yield from csv.DictReader(text.splitlines())


def mean(values: Iterable[float]) -> float | None:
    """
    Calculate the arithmetic mean of a sequence.

    Args:
        values: Numeric values to average.

    Returns:
        The mean, or None when there are no values.

    Examples:
        >>> mean([1, 2, 3])
        2.0
    """
    items = list(values)
    return statistics.fmean(items) if items else None


def numeric_columns(rows: list[dict[str, str]]) -> tuple[list[float], list[float]]:
    """
    Extract distance and consumption values from car records.

    Args:
        rows: Parsed CSV records.

    Returns:
        A pair containing valid distances and consumption values.

    Raises:
        ValueError: If there are no valid numeric records.
    """
    distances: list[float] = []
    consumptions: list[float] = []

    for row in rows:
        try:
            distance = float(row["distance"])
            consumption = float(row["consumption"])
        except (KeyError, TypeError, ValueError):
            continue

        if distance >= 0 and consumption >= 0:
            distances.append(distance)
            consumptions.append(consumption)

    if not distances or not consumptions:
        raise ValueError("No valid distance and consumption values found.")

    return distances, consumptions


def pearson_correlation(left: list[float], right: list[float]) -> float | None:
    """
    Calculate Pearson's correlation coefficient for two equal-length sequences.

    Args:
        left: Values for the first variable.
        right: Values for the second variable.

    Returns:
        The correlation coefficient, or None if it cannot be calculated.

    Examples:
        >>> pearson_correlation([1, 2, 3], [2, 4, 6])
        1.0
    """
    if len(left) != len(right) or len(left) < 2:
        return None

    left_mean = statistics.fmean(left)
    right_mean = statistics.fmean(right)
    left_delta = [value - left_mean for value in left]
    right_delta = [value - right_mean for value in right]
    denominator = (
        sum(value * value for value in left_delta)
        * sum(value * value for value in right_delta)
    ) ** 0.5
    if denominator == 0:
        return None
    return sum(a * b for a, b in zip(left_delta, right_delta)) / denominator


def format_number(value: float) -> str:
    """
    Format a number without an unnecessary trailing decimal zero.

    Args:
        value: Number to format.

    Returns:
        A compact string representation.

    Examples:
        >>> format_number(12.0)
        '12'
        >>> format_number(12.345)
        '12.345'
    """
    return f"{value:.3f}".rstrip("0").rstrip(".")


def group_means(
    rows: list[dict[str, str]], field: str
) -> dict[str, dict[str, float | None]]:
    """
    Calculate average distance and consumption for each value of a field.

    Args:
        rows: Parsed CSV records.
        field: Column used to create groups.

    Returns:
        A mapping of group names to distance and consumption means.
    """
    grouped: defaultdict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        group = row.get(field, "").strip()
        if group:
            grouped[group].append(row)

    result: dict[str, dict[str, float | None]] = {}
    for group, group_rows in sorted(grouped.items()):
        try:
            distances, consumptions = numeric_columns(group_rows)
        except ValueError:
            continue
        result[group] = {
            "distance": mean(distances),
            "consumption": mean(consumptions),
        }
    return result


def describe_correlation(value: float | None) -> str:
    """
    Translate a correlation coefficient into a concise Polish interpretation.

    Args:
        value: Pearson correlation coefficient.

    Returns:
        A Polish description of the relationship strength.

    Examples:
        >>> describe_correlation(0.8)
        'silna dodatnia'
        >>> describe_correlation(-0.1)
        'słaba lub brak'
    """
    if value is None:
        return "nieokreślona"
    magnitude = abs(value)
    if magnitude < 0.3:
        return "słaba lub brak"
    direction = "dodatnia" if value >= 0 else "ujemna"
    strength = "umiarkowana" if magnitude < 0.7 else "silna"
    return f"{strength} {direction}"


def main() -> None:
    """Download or read the data and print a practical exploratory summary."""
    rows = list(read_rows())
    if not rows:
        raise ValueError("The cars dataset is empty.")

    distances, consumptions = numeric_columns(rows)
    correlation = pearson_correlation(distances, consumptions)

    print("Eksploracja danych o pojazdach")
    print(f"LICZBA POJAZDÓW: {len(rows)}")
    print(
        "DYSTANS: "
        f"min={format_number(min(distances))}, "
        f"mediana={format_number(statistics.median(distances))}, "
        f"max={format_number(max(distances))}, "
        f"średnia={format_number(mean(distances) or 0)}"
    )
    print(
        "ZUŻYCIE: "
        f"min={format_number(min(consumptions))}, "
        f"mediana={format_number(statistics.median(consumptions))}, "
        f"max={format_number(max(consumptions))}, "
        f"średnia={format_number(mean(consumptions) or 0)}"
    )

    print("\nLICZNOŚĆ WG TYPU:")
    for vehicle_type, count in sorted(Counter(row["type"] for row in rows).items()):
        print(f"- {vehicle_type}: {count}")

    print("\nLICZNOŚĆ WG STANU:")
    for status, count in sorted(Counter(row["status"] for row in rows).items()):
        print(f"- {status}: {count}")

    print("\nŚREDNIE WG TYPU:")
    for vehicle_type, values in group_means(rows, "type").items():
        print(
            f"- {vehicle_type}: dystans={format_number(values['distance'] or 0)}, "
            f"zużycie={format_number(values['consumption'] or 0)}"
        )

    print("\nŚREDNIE WG STANU:")
    for status, values in group_means(rows, "status").items():
        print(
            f"- {status}: dystans={format_number(values['distance'] or 0)}, "
            f"zużycie={format_number(values['consumption'] or 0)}"
        )

    print("\nWNIOSKI:")
    if correlation is not None:
        print(
            "1. Zależność między dystansem a zużyciem jest "
            f"{describe_correlation(correlation)} "
            f"(r={correlation:.3f})."
        )

    type_means = group_means(rows, "type")
    highest_distance_type = max(
        type_means,
        key=lambda vehicle_type: type_means[vehicle_type]["distance"] or 0,
    )
    highest_consumption_type = max(
        type_means,
        key=lambda vehicle_type: type_means[vehicle_type]["consumption"] or 0,
    )
    print(f"2. Największy średni dystans ma typ {highest_distance_type}.")
    print(f"3. Największe średnie zużycie ma typ {highest_consumption_type}.")

    status_means = group_means(rows, "status")
    highest_distance_status = max(
        status_means,
        key=lambda status: status_means[status]["distance"] or 0,
    )
    print(f"4. Największy średni dystans ma grupa stanu: {highest_distance_status}.")


if __name__ == "__main__":
    main()
