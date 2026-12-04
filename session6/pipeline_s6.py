from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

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


def load_data(path: str | Path) -> pd.DataFrame:
    """Read a trips CSV and stop with a clear error if any column in REQUIRED_COLUMNS is missing.

    REQUIRED_COLUMNS is a module constant: the columns the five pipeline functions read.
    """
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"{path} is missing required columns: {missing}")
    print(f"load_data: {len(df)} rows from {path}")
    return df


def clean_trips(df: pd.DataFrame, max_minutes: float = 1440) -> pd.DataFrame:
    """Clean a trips DataFrame and report what changed.

    - Removes trips whose duration is missing, non-numeric, <= 0 or >= max_minutes
      (valid range is 0 < duration_minutes < max_minutes, so exactly max_minutes is removed).
    - Standardises vehicle_type with the module constant VEHICLE_MAPPING; labels not in the
      mapping become <NA> and are printed. No rows removed.
    - Adds a boolean column outside_station (missing or empty end_station_id). No rows removed.
    """
    df = df.copy()
    n_start = len(df)

    # 1. Invalid duration: the only step that removes rows
    df["duration_minutes"] = pd.to_numeric(df["duration_minutes"], errors="coerce")
    is_valid_duration = df["duration_minutes"].between(0, max_minutes, inclusive="neither")
    df = df.loc[is_valid_duration].copy()
    print(f"invalid duration (missing, non-numeric, <= 0 or >= {max_minutes} min): "
          f"removed {int((~is_valid_duration).sum())} rows")

    # 2. Standardise vehicle types (no rows removed)
    normalized = (
        df["vehicle_type"].astype("string").str.strip().str.lower()
        .str.replace(r"[\s_-]+", "", regex=True)
    )
    df["vehicle_type"] = normalized.map(VEHICLE_MAPPING)
    missing_or_unmapped_count = int(df["vehicle_type"].isna().sum())
    print(f"vehicle types: {missing_or_unmapped_count} rows missing or not in VEHICLE_MAPPING")
    unmapped = sorted(normalized[normalized.notna() & df["vehicle_type"].isna()].unique())
    if unmapped:
        print(f"  unmapped labels: {unmapped}")

    # 3. Flag trips parked outside a station (no rows removed)
    end_station_str = df["end_station_id"].astype("string")
    df["outside_station"] = end_station_str.isna() | end_station_str.str.strip().eq("")
    print(f"outside station: {int(df['outside_station'].sum())} rows flagged")

    print(f"clean_trips: {n_start} => {len(df)} rows")
    return df


def clean_outliers_iqr(df: pd.DataFrame, column: str = "duration_minutes", k: float = 1.5) -> pd.DataFrame:
    """Remove rows whose value in `column` lies outside [Q1 - k*IQR, Q3 + k*IQR].

    Rows with a missing value in `column` are also removed and counted separately.
    """
    df = df.copy()
    values = pd.to_numeric(df[column], errors="coerce")
    q1, q3 = values.quantile(0.25), values.quantile(0.75)
    iqr = q3 - q1
    lower, upper = q1 - k * iqr, q3 + k * iqr
    keep = values.between(lower, upper)
    n_missing = int(values.isna().sum())
    n_outliers = int((~keep).sum()) - n_missing
    df = df.loc[keep].copy()
    print(f"clean_outliers_iqr on {column} (k={k}, fences {lower:.2f} to {upper:.2f}): "
          f"removed {n_outliers} outliers and {n_missing} missing => {len(df)} rows")
    return df


def run_pca(df: pd.DataFrame, columns: list[str], n_components: int) -> np.ndarray:
    """Fill missing values with the column median, standardise, fit PCA and return the explained variance ratio of each component."""
    X = df[columns].apply(pd.to_numeric, errors="coerce")
    n_missing = X.isna().sum()
    for col, n in n_missing.items():
        if n > 0:
            print(f"run_pca: filled {n} missing values in {col} with the median")
    X_scaled = StandardScaler().fit_transform(SimpleImputer(strategy="median").fit_transform(X))
    pca = PCA(n_components=n_components).fit(X_scaled)
    ratios = pca.explained_variance_ratio_
    print(f"run_pca: {len(X)} rows, {len(columns)} columns, explained variance "
          f"{np.round(ratios, 4).tolist()} (cumulative {ratios.sum():.4f})")
    return ratios


def train_eval_model(df: pd.DataFrame, target: str, features: list[str], model) -> dict[str, float]:
    """Split 80/20 (random_state=42), fit preprocessing and model on the training rows only, and return train R², test R² and test MAE.

    Numeric features: median imputation. Text features: missing becomes "unknown", then one-hot encoding.
    Rows with a missing target are removed and reported.
    """
    n_missing_target = int(df[target].isna().sum())
    data = df.dropna(subset=[target])
    print(f"train_eval_model: removed {n_missing_target} rows with missing {target} => {len(data)} rows")

    X, y = data[features], data[target]
    numeric = [c for c in features if pd.api.types.is_numeric_dtype(X[c])]
    categorical = [c for c in features if c not in numeric]

    preprocess = ColumnTransformer([
        ("num", SimpleImputer(strategy="median"), numeric),
        ("cat", Pipeline([
            ("fill", SimpleImputer(strategy="constant", fill_value="unknown")),
            ("ohe", OneHotEncoder(drop="first", handle_unknown="ignore", sparse_output=False)),
        ]), categorical),
    ])
    pipe = Pipeline([("prep", preprocess), ("model", clone(model))])

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    pipe.fit(X_train, y_train)
    pred_train, pred_test = pipe.predict(X_train), pipe.predict(X_test)

    results = {
        "train_r2": r2_score(y_train, pred_train),
        "test_r2": r2_score(y_test, pred_test),
        "test_mae": mean_absolute_error(y_test, pred_test),
    }
    print(f"train_eval_model ({type(model).__name__}): train {len(X_train)} / test {len(X_test)} rows, "
          f"train R² {results['train_r2']:.4f}, test R² {results['test_r2']:.4f}, test MAE {results['test_mae']:.4f}")
    return results