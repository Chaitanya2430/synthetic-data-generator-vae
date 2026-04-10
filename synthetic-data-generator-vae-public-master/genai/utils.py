# utils.py
# genai/utils.py
import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
import pickle
from typing import Tuple, Dict, Any

def load_and_preprocess(csv_path: str,
                        id_column: str = "PatientID") -> Tuple[pd.DataFrame, MinMaxScaler, Dict[str, Any]]:
    """
    Load CSV and return:
      - df_scaled: DataFrame ready for model (numeric scaled + one-hot columns), dtype float32
      - scaler: MinMaxScaler fitted on numeric columns (so we can inverse-transform numeric data)
      - meta: dictionary containing original_columns, id_column (if dropped), numeric_cols, categorical_cols,
              onehot_map (mapping categorical -> list of one-hot columns), cat_values (mapping categorical -> categories list),
              encoded_columns (final df_scaled column order), id_values (original id list if existed)
    """
    df = pd.read_csv(csv_path)
    original_columns = df.columns.tolist()

    meta: Dict[str, Any] = {
        "original_columns": original_columns,
        "id_column": None,
        "id_values": None,
        "numeric_columns": [],
        "categorical_columns": [],
        "onehot_map": {},        # categorical_col -> [onehot_colnames...]
        "cat_values": {},        # categorical_col -> [category_values...]
        "encoded_columns": []    # final df_scaled columns order
    }

    # Drop/record id column
    if id_column in df.columns:
        meta["id_column"] = id_column
        meta["id_values"] = df[id_column].astype(str).tolist()
        df = df.drop(columns=[id_column])

    # Replace common missing markers
    df = df.replace(["?", "N/A", "na", "none", "None", ""], np.nan)

    # Detect categorical columns (objects or category dtype)
    categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()

    # Attempt to convert datetime-like object columns into numeric (epoch seconds)
    # If converted, they won't be listed as categorical after conversion.
    converted = []
    for col in list(categorical_cols):
        try:
            if df[col].notna().sum() == 0:
                continue
            dt = pd.to_datetime(df[col], infer_datetime_format=True, errors="raise")
            df[col] = (dt.astype("int64") // 10**9)
            converted.append(col)
        except Exception:
            # not a datetime-like column
            pass

    # Recompute categorical columns after potential conversions
    categorical_cols = [c for c in df.select_dtypes(include=["object", "category"]).columns.tolist()]

    # Numeric columns
    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()

    # Fill missing values
    for col in numeric_cols:
        if df[col].isna().any():
            df[col] = df[col].fillna(df[col].median())
    for col in categorical_cols:
        if df[col].isna().any():
            df[col] = df[col].fillna("missing")
        # ensure string type for consistent categories
        df[col] = df[col].astype(str)

    # Build one-hot encoding for categorical columns (do NOT drop first so we can invert)
    if categorical_cols:
        df_dummies = pd.get_dummies(df[categorical_cols], prefix=categorical_cols, prefix_sep="_", drop_first=False)
        # Build mapping: original categorical column -> dummy column names and category order
        for col in categorical_cols:
            # pandas get_dummies naming matches f"{col}_{category}"
            cats = sorted(df[col].astype("category").cat.categories.tolist())
            dummy_cols = [f"{col}_{cat}" for cat in cats]
            # But get_dummies only creates columns for categories present; so intersect
            dummy_cols = [c for c in df_dummies.columns if c.startswith(f"{col}_")]
            # To ensure consistent category ordering, extract the value part:
            cat_values = [c.split(f"{col}_", 1)[1] for c in dummy_cols]
            meta["onehot_map"][col] = dummy_cols
            meta["cat_values"][col] = cat_values
    else:
        df_dummies = pd.DataFrame(index=df.index)

    # Scale numeric columns only (MinMaxScaler)
    scaler = MinMaxScaler()
    if numeric_cols:
        num_vals = df[numeric_cols].values.astype(float)
        scaled_nums = scaler.fit_transform(num_vals)
        df_nums_scaled = pd.DataFrame(scaled_nums, columns=numeric_cols, index=df.index)
    else:
        # create empty DF
        df_nums_scaled = pd.DataFrame(index=df.index)

    # Final encoded dataframe: numeric scaled cols + dummy cols (one-hot)
    df_encoded = pd.concat([df_nums_scaled.reset_index(drop=True),
                            df_dummies.reset_index(drop=True)], axis=1)

    # Final column order (keep numeric first then dummies)
    encoded_columns = df_encoded.columns.tolist()

    # Fill metadata
    meta["numeric_columns"] = numeric_cols
    meta["categorical_columns"] = categorical_cols
    meta["encoded_columns"] = encoded_columns

    # Ensure dtype float32 for training
    df_encoded = df_encoded.astype("float32")

    return df_encoded, scaler, meta


def save_meta_and_scaler(scaler, meta: dict, model_dir: str = "models"):
    import os, pickle
    os.makedirs(model_dir, exist_ok=True)
    scaler_path = os.path.join(model_dir, "scaler.pkl")
    meta_path = os.path.join(model_dir, "meta.pkl")
    with open(scaler_path, "wb") as f:
        pickle.dump(scaler, f)
    with open(meta_path, "wb") as f:
        pickle.dump(meta, f)
    return scaler_path, meta_path
