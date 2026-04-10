# genai/generate_data.py
# genai/generate_data.py

import torch
import numpy as np
import pandas as pd
import pickle
import os
from .vae_model import VAE

def load_model_and_meta(model_dir="models"):
    model_path = os.path.join(model_dir, "vae_model.pth")
    scaler_path = os.path.join(model_dir, "scaler.pkl")
    meta_path = os.path.join(model_dir, "meta.pkl")
    with open(scaler_path, "rb") as f:
        scaler = pickle.load(f)
    with open(meta_path, "rb") as f:
        meta = pickle.load(f)
    # Create model instance
    input_dim = len(meta["encoded_columns"])
    model = VAE(input_dim)
    model.load_state_dict(torch.load(model_path, map_location='cpu'))
    model.eval()
    return model, scaler, meta

def generate_synthetic(n_rows: int, model_dir: str = "models"):
    model, scaler, meta = load_model_and_meta(model_dir)
    input_dim = len(meta["encoded_columns"])

    # sample z with dimension matching the VAE latent size:
    # we assume VAE exposes mu_layer.out_features like in your earlier code
    latent_dim = getattr(model, "mu_layer").out_features if hasattr(model, "mu_layer") else None
    if latent_dim is None:
        # fallback: try to infer latent dim by sampling latent from decoder input size
        # (this is fragile - but best-effort; ideally VAE should expose latent dim)
        raise RuntimeError("VAE class must expose mu_layer.out_features (latent dimension).")

    with torch.no_grad():
        z = torch.randn(n_rows, latent_dim)
        # Use decoder to produce reconstructions in encoded space
        recon_t = model.decoder(z)      # shape (n_rows, input_dim)
        recon = recon_t.cpu().numpy()

    # Build DataFrame in encoded space
    df_gen = pd.DataFrame(recon, columns=meta["encoded_columns"])

    # 1) Inverse transform numeric columns (they were scaled via scaler)
    numeric_cols = meta.get("numeric_columns", [])
    if numeric_cols:
        try:
            # scaler expects order consistent with numeric_cols
            scaled_numeric = df_gen[numeric_cols].values.astype(float)
            inv_numeric = scaler.inverse_transform(scaled_numeric)
            df_gen[numeric_cols] = inv_numeric
        except Exception as e:
            # If something goes wrong, leave numeric as-is but warn
            print("Warning: numeric inverse transform failed:", e)

    # 2) Convert one-hot groups back to categorical values using argmax on the group's columns
    onehot_map = meta.get("onehot_map", {})
    cat_values_map = meta.get("cat_values", {})
    for cat_col, dummy_cols in onehot_map.items():
        # If dummy columns not present (rare), skip
        present_cols = [c for c in dummy_cols if c in df_gen.columns]
        if not present_cols:
            # nothing to decode for this column
            continue
        arr = df_gen[present_cols].values.astype(float)
        # argmax across dummy columns
        idx = np.argmax(arr, axis=1)
        # map idx -> category label
        choices = [col.split(f"{cat_col}_", 1)[1] for col in present_cols]
        # choices should match cat_values_map[cat_col] in order; we use present_cols order
        decoded = [choices[i] for i in idx]
        df_gen[cat_col] = decoded
        # drop dummy columns
        df_gen.drop(columns=present_cols, inplace=True)

    # 3) Reconstruct final dataframe with original columns order
    final_cols = []
    # if id column existed, handle it
    id_col = meta.get("id_column")
    id_values = meta.get("id_values")
    if id_col:
        # If user requested same number of rows as original, reuse original ids (first n_rows)
        if id_values and len(id_values) >= n_rows:
            final_ids = id_values[:n_rows]
        else:
            # create new ids in form P0001 ...
            final_ids = [f"P{i:04d}" for i in range(1, n_rows+1)]
        df_gen[id_col] = final_ids
        final_cols.append(id_col)

    # Add the rest columns in original order (excluding id column)
    for col in meta["original_columns"]:
        if col == id_col:
            continue
        if col in df_gen.columns:
            final_cols.append(col)
        else:
            # If original column was dropped (rare) or not reconstructed, try to fill with NaN
            final_cols.append(col)
            df_gen[col] = pd.NA

    # Limit DataFrame to final_cols in that order
    df_out = df_gen[final_cols]

    # Try to coerce numeric columns in original dataframe to numeric dtype
    for col in meta.get("numeric_columns", []):
        if col in df_out.columns:
            df_out[col] = pd.to_numeric(df_out[col], errors="coerce")

    return df_out

def save_synthetic(df: pd.DataFrame, out_path: str = "synthetic_output.csv"):
    df.to_csv(out_path, index=False)
    return out_path

