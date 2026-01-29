"""
Generate synthetic training data and train TierClassifier. Saves tier_classifier.pth.
Run from project root: python -m src.ml_priority.train_tier_classifier
"""

import sys
from pathlib import Path

import torch
import torch.nn as nn
import numpy as np

# Ensure project root on path
ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.ml_priority.ml_tier_classifier import TierClassifier, SEQ_LEN, FEAT_DIM


def generate_critical_seq() -> np.ndarray:
    """Cardiac / critical → Tier1 (label 0)."""
    base = np.array([0.95, 0.1, 0.9, 0.95], dtype=np.float32)
    seq = np.zeros((SEQ_LEN, FEAT_DIM), dtype=np.float32)
    seq[:, :4] = np.random.normal(base, 0.05, (SEQ_LEN, 4)).astype(np.float32)
    seq = np.clip(seq, 0, 1)
    seq[:, 4:] = np.random.rand(SEQ_LEN, FEAT_DIM - 4).astype(np.float32) * 0.3
    return seq


def generate_hft_seq() -> np.ndarray:
    """HFT → Tier1 (label 0)."""
    base = np.array([0.98, 0.15, 0.95, 0.98], dtype=np.float32)
    seq = np.zeros((SEQ_LEN, FEAT_DIM), dtype=np.float32)
    seq[:, :4] = np.random.normal(base, 0.03, (SEQ_LEN, 4)).astype(np.float32)
    seq = np.clip(seq, 0, 1)
    seq[:, 4:] = np.random.rand(SEQ_LEN, FEAT_DIM - 4).astype(np.float32) * 0.2
    return seq


def generate_routine_seq() -> np.ndarray:
    """Routine IoT / supply → Tier3 (label 2)."""
    base = np.array([0.2, 0.01, 0.5, 0.1], dtype=np.float32)
    seq = np.zeros((SEQ_LEN, FEAT_DIM), dtype=np.float32)
    seq[:, :4] = np.random.normal(base, 0.1, (SEQ_LEN, 4)).astype(np.float32)
    seq = np.clip(seq, 0, 1)
    seq[:, 4:] = np.random.rand(SEQ_LEN, FEAT_DIM - 4).astype(np.float32) * 0.4
    return seq


def generate_mid_seq() -> np.ndarray:
    """Mid urgency → Tier2 (label 1)."""
    base = np.array([0.65, 0.05, 0.7, 0.5], dtype=np.float32)
    seq = np.zeros((SEQ_LEN, FEAT_DIM), dtype=np.float32)
    seq[:, :4] = np.random.normal(base, 0.08, (SEQ_LEN, 4)).astype(np.float32)
    seq = np.clip(seq, 0, 1)
    seq[:, 4:] = np.random.rand(SEQ_LEN, FEAT_DIM - 4).astype(np.float32) * 0.35
    return seq


def generate_training_data(n_total: int = 10_000) -> tuple:
    """Synthetic labeled (sequence, tier_index). Tier0=Tier1, Tier1=Tier2, Tier2=Tier3."""
    X, y = [], []
    # Cardiac / critical → Tier1 (0)
    for _ in range(n_total // 10 * 3):
        X.append(generate_critical_seq())
        y.append(0)
    # HFT → Tier1 (0)
    for _ in range(n_total // 10 * 25):
        X.append(generate_hft_seq())
        y.append(0)
    # Mid → Tier2 (1)
    for _ in range(n_total // 10 * 2):
        X.append(generate_mid_seq())
        y.append(1)
    # Routine → Tier3 (2)
    for _ in range(n_total // 10 * 45):
        X.append(generate_routine_seq())
        y.append(2)
    # Pad to n_total
    while len(X) < n_total:
        X.append(generate_routine_seq())
        y.append(2)
    X = np.stack(X[:n_total], axis=0).astype(np.float32)
    y = np.array(y[:n_total], dtype=np.int64)
    return X, y


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    X, y = generate_training_data(10_000)
    X_t = torch.from_numpy(X)
    y_t = torch.from_numpy(y)
    dataset = torch.utils.data.TensorDataset(X_t, y_t)
    loader = torch.utils.data.DataLoader(dataset, batch_size=64, shuffle=True, num_workers=0)

    model = TierClassifier().to(device)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    criterion = nn.CrossEntropyLoss()

    model.train()
    for epoch in range(15):
        total_loss = 0.0
        for batch_x, batch_y in loader:
            batch_x, batch_y = batch_x.to(device), batch_y.to(device)
            opt.zero_grad()
            probs = model(batch_x)
            loss = criterion(probs, batch_y)
            loss.backward()
            opt.step()
            total_loss += loss.item()
        if (epoch + 1) % 5 == 0:
            print(f"Epoch {epoch+1} loss={total_loss/len(loader):.4f}")

    model.eval()
    out_path = Path(__file__).resolve().parent / "tier_classifier.pth"
    torch.save(model.state_dict(), out_path)
    print(f"Saved {out_path}")


if __name__ == "__main__":
    main()
