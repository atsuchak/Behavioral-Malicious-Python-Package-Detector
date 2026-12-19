"""Preprocess QUT-DV25 behavioral trace CSVs into train/val/test splits and artifacts."""

import json
import re
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

RANDOM_STATE = 42
CORR_THRESHOLD = 0.95
DEMO_SAMPLE_COUNT = 15

TRACE_FILES = [
    "QUT-DV25_Filetop_Traces.csv",
    "QUT-DV25_Install_Traces.csv",
    "QUT-DV25_Opensnoop_Traces.csv",
    "QUT-DV25_SysCall_Traces.csv",
    "QUT-DV25_TCP_Traces.csv",
]


def _clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Strip whitespace and collapse internal spaces in column names."""
    df = df.copy()
    df.columns = [re.sub(r"\s+", "", col.strip()) for col in df.columns]
    return df


def load_and_merge(dataset_dir: Path) -> pd.DataFrame:
    """Inner-join the 5 numeric behavioral trace CSVs on Package_Name."""
    merged: pd.DataFrame | None = None

    for idx, filename in enumerate(TRACE_FILES):
        path = dataset_dir / filename
        if not path.exists():
            raise FileNotFoundError(f"Missing dataset file: {path}")

        df = _clean_columns(pd.read_csv(path))
        df = df.drop_duplicates(subset=["Package_Name"]).reset_index(drop=True)

        numeric_cols = [
            col
            for col in df.select_dtypes(include=[np.number]).columns
            if col != "Level"
        ]
        keep_cols = ["Package_Name"] + (["Level"] if idx == 0 else []) + numeric_cols
        df = df[keep_cols]

        if merged is None:
            merged = df
        else:
            merged = merged.merge(df, on="Package_Name", how="inner", validate="one_to_one")

    assert merged is not None
    return merged.drop_duplicates(subset=["Package_Name"]).reset_index(drop=True)


def select_features(X_train: pd.DataFrame, corr_threshold: float = CORR_THRESHOLD) -> list[str]:
    """Drop zero-variance and highly correlated features using Train data only."""
    non_constant = [col for col in X_train.columns if X_train[col].nunique(dropna=True) > 1]
    X_var = X_train[non_constant]

    corr_matrix = X_var.corr().abs()
    upper = corr_matrix.where(np.triu(np.ones(corr_matrix.shape), k=1).astype(bool))
    to_drop = {col for col in upper.columns if (upper[col] > corr_threshold).any()}

    return [col for col in non_constant if col not in to_drop]


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent
    dataset_dir = root_dir / "dataset"
    if not dataset_dir.exists():
        dataset_dir = root_dir / "Dataset"
    artifacts_dir = root_dir / "artifacts"
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    df = load_and_merge(dataset_dir)
    feature_cols = [col for col in df.columns if col not in ("Package_Name", "Level")]

    X = df[feature_cols]
    y = df["Level"].astype(int)
    pkg_names = df["Package_Name"]

    # 70% Train, 15% Validation, 15% Test (stratified)
    X_train, X_temp, y_train, y_temp, _, pkg_temp = train_test_split(
        X, y, pkg_names, test_size=0.30, stratify=y, random_state=RANDOM_STATE
    )
    X_val, X_test, y_val, y_test, _, pkg_test = train_test_split(
        X_temp, y_temp, pkg_temp, test_size=0.50, stratify=y_temp, random_state=RANDOM_STATE
    )

    # Impute missing values using Train medians only
    train_medians = X_train.median()
    X_train = X_train.fillna(train_medians)
    X_val = X_val.fillna(train_medians)
    X_test = X_test.fillna(train_medians)

    # Feature selection on Train only
    selected_cols = select_features(X_train)
    X_train = X_train[selected_cols]
    X_val = X_val[selected_cols]
    X_test = X_test[selected_cols]

    # Fit StandardScaler on Train only
    scaler = StandardScaler()
    X_train_scaled = pd.DataFrame(
        scaler.fit_transform(X_train), columns=selected_cols, index=X_train.index
    )
    X_val_scaled = pd.DataFrame(
        scaler.transform(X_val), columns=selected_cols, index=X_val.index
    )

    train_out = X_train_scaled.copy()
    train_out["Level"] = y_train.values
    train_out.to_csv(artifacts_dir / "train.csv", index=False)

    val_out = X_val_scaled.copy()
    val_out["Level"] = y_val.values
    val_out.to_csv(artifacts_dir / "val.csv", index=False)

    # Keep unscaled test_samples.csv so UI displays real stats and predict.py scales via scaler.joblib
    test_out = X_test.copy()
    test_out.insert(0, "Package_Name", pkg_test.values)
    test_out["Level"] = y_test.values
    test_out.to_csv(artifacts_dir / "test_samples.csv", index=False)

    demo_out, _ = train_test_split(
        test_out.drop(columns=["Level"]),
        train_size=DEMO_SAMPLE_COUNT,
        stratify=test_out["Level"],
        random_state=RANDOM_STATE,
    )
    demo_out.to_csv(artifacts_dir / "demo_upload_samples.csv", index=False)

    medians_dict = {col: float(train_medians[col]) for col in selected_cols}
    with open(artifacts_dir / "feature_columns.json", "w", encoding="utf-8") as f:
        json.dump({"features": selected_cols, "medians": medians_dict}, f, indent=2)

    joblib.dump(scaler, artifacts_dir / "scaler.joblib")

    print(f"Merged rows: {len(df)} | Initial numeric features: {len(feature_cols)}")
    print(f"Selected features: {len(selected_cols)}")
    print(f"Split rows -> Train: {len(train_out)}, Val: {len(val_out)}, Test: {len(test_out)}")
    print(f"Saved artifacts to: {artifacts_dir}")


if __name__ == "__main__":
    main()
