"""Wizualizacja krajów o najwyższym PKB per capita."""

import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter


DATA_FILE = Path(__file__).with_name("data.csv")
OUTPUT_FILE = Path(__file__).with_name("gdp_per_capita_top10.png")
TOP_N = 10


def format_usd(value: float) -> str:
    """Formatuje kwoty w tysiącach dolarów, gdy wartość osiąga 1000 USD."""
    if abs(value) >= 1_000:
        return f"${value / 1_000:,.1f}K"
    return f"${value:,.0f}"


def load_data(path: Path) -> list[dict[str, float | str]]:
    """Wczytuje kraje i ich PKB per capita z pliku CSV."""
    with path.open(encoding="utf-8", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        if not reader.fieldnames or "country" not in reader.fieldnames or "percapita" not in reader.fieldnames:
            raise ValueError("Plik CSV musi zawierać kolumny 'country' i 'percapita'.")

        rows = [
            {"country": row["country"].strip(), "percapita": float(row["percapita"])}
            for row in reader
            if row.get("country") and row.get("percapita")
        ]

    if not rows:
        raise ValueError("Plik CSV nie zawiera poprawnych danych o PKB per capita.")
    return rows


def create_chart(rows: list[dict[str, float | str]]) -> None:
    """Tworzy i zapisuje wykres dziesięciu krajów o najwyższym PKB per capita."""
    top_countries = sorted(rows, key=lambda row: float(row["percapita"]), reverse=True)[:TOP_N]
    average = sum(float(row["percapita"]) for row in top_countries) / len(top_countries)

    # Odwrócenie kolejności umieszcza lidera rankingu na górze wykresu.
    countries = [str(row["country"]) for row in reversed(top_countries)]
    values = [float(row["percapita"]) for row in reversed(top_countries)]
    colors = ["#17365D"] * len(values)
    colors[-3:] = ["#D99A2B", "#C47A20", "#A95432"]

    plt.style.use("seaborn-v0_8-whitegrid")
    fig, ax = plt.subplots(figsize=(12, 7.5), layout="constrained")
    bars = ax.barh(
        countries,
        values,
        color=colors,
        edgecolor="white",
        linewidth=0.8,
        label="PKB per capita",
        zorder=3,
    )
    ax.axvline(
        average,
        color="#B23A48",
        linewidth=2,
        linestyle=(0, (5, 3)),
        label=f"Średnia dla top 10: {format_usd(average)}",
        zorder=4,
    )

    ax.bar_label(
        bars,
        labels=[format_usd(value) for value in values],
        padding=7,
        fontsize=9,
        color="#263238",
    )
    ax.set_title(
        "PKB per capita — 10 krajów o najwyższej wartości",
        loc="left",
        fontsize=17,
        fontweight="bold",
        color="#17365D",
        pad=18,
    )
    ax.set_xlabel("PKB per capita (USD)", fontsize=11, labelpad=10)
    ax.set_ylabel("Kraj", fontsize=11, labelpad=10)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: format_usd(value)))
    ax.set_xlim(0, max(values) * 1.22)
    ax.grid(axis="x", color="#DCE2E8", linewidth=0.8, zorder=0)
    ax.grid(axis="y", visible=False)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0, labelsize=10)
    ax.tick_params(axis="x", colors="#52616B")
    ax.legend(loc="lower right", frameon=True, framealpha=0.95, edgecolor="#DCE2E8")
    ax.text(
        0,
        -0.13,
        "Źródło: data.csv  •  Średnia obliczona dla 10 krajów z najwyższym PKB per capita",
        transform=ax.transAxes,
        fontsize=9,
        color="#65737E",
    )

    fig.savefig(OUTPUT_FILE, dpi=220, bbox_inches="tight", facecolor="white")
    print(f"Wykres zapisano w: {OUTPUT_FILE}")
    plt.show()
    plt.close(fig)


def main() -> None:
    rows = load_data(DATA_FILE)
    create_chart(rows)


if __name__ == "__main__":
    main()