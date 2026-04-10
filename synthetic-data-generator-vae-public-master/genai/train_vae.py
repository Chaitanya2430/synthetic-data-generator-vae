# genai/train_vae.py
# genai/train_vae.py
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from .vae_model import VAE
from .utils import load_and_preprocess, save_meta_and_scaler
import os

def train_from_csv(csv_path, model_save_dir="models", epochs=20, batch_size=32, lr=1e-3, id_column="PatientID"):
    # Preprocess and receive metadata
    df_scaled, scaler, meta = load_and_preprocess(csv_path, id_column)

    data = torch.tensor(df_scaled.values, dtype=torch.float32)
    dataset = TensorDataset(data)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

    input_dim = data.shape[1]
    model = VAE(input_dim)             # expects input_dim
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.MSELoss(reduction='sum')

    model.train()
    for epoch in range(epochs):
        total_loss = 0.0
        for batch in loader:
            x = batch[0]
            recon, mu, logvar = model(x)
            recon_loss = loss_fn(recon, x)
            kl_loss = -0.5 * torch.sum(1 + logvar - mu.pow(2) - logvar.exp())
            loss = recon_loss + 1e-3 * kl_loss
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total_loss += loss.item()
        avg_loss = total_loss / len(dataset)
        print(f"Epoch {epoch+1}/{epochs} - avg loss: {avg_loss:.4f}")

    # Save model + scaler + meta
    os.makedirs(model_save_dir, exist_ok=True)
    model_path = os.path.join(model_save_dir, "vae_model.pth")
    torch.save(model.state_dict(), model_path)

    # Save scaler and meta with helper
    save_meta_and_scaler(scaler, meta, model_save_dir)

    print(f"Saved model to {model_path} and metadata to {model_save_dir}")
    return model_path, model_save_dir
