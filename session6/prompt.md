Please review the two functions below, following the "Code review (Session 6)" section of your instructions.

Context: they read and clean bike-sharing trip CSVs for Lyon, Paris and Marseille. They are called from a notebook as
clean_trips(load_data(path)). Test: on Lyon this must return exactly 6795 rows.

import pandas as pd

REQUIRED_COLUMNS = [
    "duration_minutes", "vehicle_type", "end_station_id",
    "distance_km", "battery_start_pct", "price_eur",
]

VEHICLE_MAPPING = {
    "ebike": "e-bike",
    "electricbike": "e-bike",
    "electricbicycle": "e-bike",
    "scooter": "scooter",
    "electricscooter": "scooter",
    "escooter": "scooter",
    "trottinette": "scooter",
    "mechanicalbike": "mechanical_bike",
    "mechanicalbicycle": "mechanical_bike",
    "regularbike": "mechanical_bike",
    "normalbike": "mechanical_bike",
}


def load_data(path: str) -> pd.DataFrame:
    """Read a trips CSV and stop with a clear error if a needed column is missing."""
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"{path} is missing required columns: {missing}")
    print(f"load_data: {len(df)} rows from {path}")
    return df


def clean_trips(df: pd.DataFrame, max_minutes: float = 1440) -> pd.DataFrame:
    """Remove trips with an invalid duration, standardise vehicle types and flag outside-station trips."""
    df = df.copy()
    n_start = len(df)

    # 1. Invalid duration: the only step that removes rows
    df["duration_minutes"] = pd.to_numeric(df["duration_minutes"], errors="coerce")
    invalid = (
        df["duration_minutes"].isna()
        | (df["duration_minutes"] <= 0)
        | (df["duration_minutes"] >= max_minutes)
    )
    df = df.loc[~invalid].copy()
    print(f"invalid duration (<= 0 or >= {max_minutes} min): removed {int(invalid.sum())} rows")

    # 2. Standardise vehicle types (no rows removed)
    normalized = (
        df["vehicle_type"].astype("string").str.strip().str.lower()
        .str.replace(r"[\s_-]+", "", regex=True)
    )
    df["vehicle_type"] = normalized.map(VEHICLE_MAPPING)
    unknown = int(df["vehicle_type"].isna().sum())
    print(f"vehicle types: {unknown} rows with an unknown label")

    # 3. Flag trips parked outside a station (no rows removed)
    end_station = df["end_station_id"].astype("string")
    df["outside_station"] = end_station.isna() | end_station.str.strip().eq("").fillna(False)
    print(f"outside station: {int(df['outside_station'].sum())} rows flagged")

    print(f"clean_trips: {n_start} => {len(df)} rows")
    return df
