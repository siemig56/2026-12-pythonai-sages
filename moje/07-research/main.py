"""Create actinogram and day-by-day activity charts from mission sensor data."""

from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch


DATA_URL = "https://python3.info/_static/aatc-mission-exp12.xlsx"
DATA_SHEET = "Luminance"
LIGHT_THRESHOLD_LUX = 10.0
ACTIVE_MEASUREMENT_RATIO = 0.5
OUTPUT_DIRECTORY = Path(__file__).parent


def load_luminance() -> pd.DataFrame:
    """Download and validate the luminance readings from the mission workbook.

    Returns:
        A dataframe with valid UTC timestamps and non-negative luminance values.

    Raises:
        OSError: If the workbook cannot be downloaded.
        ValueError: If the workbook is missing required columns or valid readings.
    """
    with urlopen(DATA_URL, timeout=30) as response:
        workbook = BytesIO(response.read())

    readings = pd.read_excel(
        workbook,
        sheet_name=DATA_SHEET,
        header=1,
        engine="openpyxl",
    )
    if not isinstance(readings, pd.DataFrame):
        raise TypeError(f"Expected {DATA_SHEET!r} to contain a single worksheet.")
    required_columns = {"datetime", "value"}
    missing_columns = required_columns.difference(readings.columns)
    if missing_columns:
        raise ValueError(
            f"The {DATA_SHEET!r} sheet is missing columns: "
            f"{', '.join(sorted(missing_columns))}."
        )

    valid_readings = (
        readings.assign(
            datetime=lambda frame: pd.to_datetime(
                frame["datetime"], errors="coerce", utc=True
            ),
            value=lambda frame: pd.to_numeric(frame["value"], errors="coerce"),
        )
        .dropna(subset=["datetime", "value"])
        .loc[lambda frame: frame["value"] >= 0]
    )
    if valid_readings.empty:
        raise ValueError("The luminance sheet contains no valid sensor readings.")

    return valid_readings


def build_hourly_activity(readings: pd.DataFrame) -> pd.DataFrame:
    """Classify each observed hour as active or inactive, preserving missing hours.

    An hour is active when at least half of its readings meet the light threshold.
    Hours without readings remain missing rather than being treated as inactivity.

    Args:
        readings: Valid luminance readings containing ``datetime`` and ``value``.

    Returns:
        A date-by-hour dataframe with 1 for active, 0 for inactive, and NaN for
        hours without measurements.

    Raises:
        ValueError: If ``readings`` is empty.
    """
    if readings.empty:
        raise ValueError("Cannot build activity data from an empty readings table.")

    hourly_ratios = (
        readings.assign(
            day=lambda frame: frame["datetime"].dt.normalize(),
            hour=lambda frame: frame["datetime"].dt.hour,
            active=lambda frame: frame["value"] >= LIGHT_THRESHOLD_LUX,
        )
        .groupby(["day", "hour"], observed=True)["active"]
        .mean()
        .unstack("hour")
    )
    all_days = pd.date_range(
        hourly_ratios.index.min(),
        hourly_ratios.index.max(),
        freq="D",
    )
    hourly_ratios = hourly_ratios.reindex(index=all_days, columns=range(24))
    return hourly_ratios.ge(ACTIVE_MEASUREMENT_RATIO).where(hourly_ratios.notna())


def save_actinogram(activity: pd.DataFrame) -> Path:
    """Save an hourly, day-by-day binary activity heatmap.

    Args:
        activity: Date-by-hour activity data where missing hours are NaN.

    Returns:
        The path of the saved actinogram image.
    """
    output_path = OUTPUT_DIRECTORY / "actinogram.png"
    colors = ListedColormap(["#DCE3EA", "#E0A52B"])
    colors.set_bad("#F3F4F6")
    matrix = np.ma.masked_invalid(activity.to_numpy(dtype=float))

    fig, ax = plt.subplots(
        figsize=(13, max(4.5, len(activity.index) * 0.55)),
        layout="constrained",
    )
    ax.imshow(
        matrix,
        aspect="auto",
        interpolation="none",
        cmap=colors,
        vmin=0,
        vmax=1,
    )
    ax.set_xticks(range(24), labels=[f"{hour:02d}:00" for hour in range(24)])
    ax.set_yticks(
        range(len(activity.index)),
        labels=[day.strftime("%Y-%m-%d") for day in activity.index],
    )
    ax.set_xlabel("Godzina (UTC)")
    ax.set_ylabel("Dzień")
    ax.set_title(
        f"Actinogram — aktywność przy oświetleniu ≥ {LIGHT_THRESHOLD_LUX:g} lx",
        loc="left",
        fontsize=15,
        fontweight="bold",
        color="#17365D",
        pad=14,
    )
    ax.set_xticks(np.arange(-0.5, 24, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(activity.index), 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=1.2)
    ax.tick_params(which="minor", bottom=False, left=False)
    ax.legend(
        handles=[
            Patch(facecolor="#E0A52B", label="Aktywność"),
            Patch(facecolor="#DCE3EA", label="Brak aktywności"),
            Patch(facecolor="#F3F4F6", label="Brak pomiaru"),
        ],
        loc="upper right",
        ncols=3,
        frameon=True,
    )
    fig.savefig(output_path, dpi=220, facecolor="white")
    plt.show()
    plt.close(fig)
    return output_path


def save_daily_activity(activity: pd.DataFrame) -> Path:
    """Save the share of observed hours classified as active for each day.

    Args:
        activity: Date-by-hour activity data where missing hours are NaN.

    Returns:
        The path of the saved daily activity chart.
    """
    output_path = OUTPUT_DIRECTORY / "daily_activity.png"
    observed_hours = activity.notna().sum(axis=1)
    active_hours = activity.eq(True).sum(axis=1)
    percentages = active_hours.div(observed_hours.where(observed_hours > 0)).mul(100)

    fig, ax = plt.subplots(figsize=(12, 6), layout="constrained")
    bars = ax.bar(
        range(len(activity.index)),
        percentages.fillna(0),
        color="#2B6F8A",
        width=0.68,
        edgecolor="white",
        linewidth=0.8,
        zorder=3,
    )
    for position, bar in enumerate(bars):
        if observed_hours.iloc[position]:
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 2,
                f"{active_hours.iloc[position]}/{observed_hours.iloc[position]} h",
                ha="center",
                va="bottom",
                fontsize=9,
                color="#263238",
            )

    ax.set_xticks(
        range(len(activity.index)),
        labels=[day.strftime("%Y-%m-%d") for day in activity.index],
    )
    ax.set_ylim(0, 115)
    ax.set_ylabel("Godziny aktywne (% zaobserwowanych godzin)")
    ax.set_xlabel("Dzień (UTC)")
    ax.set_title(
        "Aktywność według dni",
        loc="left",
        fontsize=15,
        fontweight="bold",
        color="#17365D",
        pad=14,
    )
    ax.grid(axis="y", color="#DCE2E8", linewidth=0.8, zorder=0)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.savefig(output_path, dpi=220, facecolor="white")
    plt.show()
    plt.close(fig)
    return output_path


def main() -> None:
    """Download sensor data, generate both charts, and display their locations."""
    readings = load_luminance()
    activity = build_hourly_activity(readings)
    print(f"Actinogram zapisano w: {save_actinogram(activity)}")
    print(f"Wykres aktywności dziennej zapisano w: {save_daily_activity(activity)}")


if __name__ == "__main__":
    main()
