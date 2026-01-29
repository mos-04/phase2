"""
LSTM-based priority model for transaction tier assignment.
Input: sequence of 10 txs x 20 features → P(t) in [0,1].
Domain-aware thresholds: healthcare cardiac=0.95, HFT=0.98, IoT alarm=0.99.
"""

import os
import json
import hashlib
from pathlib import Path

import torch
import torch.nn as nn
import numpy as np

# Domain config: precision, recall, threshold for tier cutoff
DOMAINS = {
    "healthcare": {"prec": 0.97, "rec": 0.93, "thresh": 0.95},
    "finance": {"prec": 0.95, "rec": 0.90, "thresh": 0.98},
    "iot": {"prec": 0.99, "rec": 0.89, "thresh": 0.99},
    "supply": {"prec": 0.92, "rec": 0.88, "thresh": 0.60},
    "gaming": {"prec": 0.94, "rec": 0.85, "thresh": 0.70},
}

# Feature dim per tx: 20; sequence length: 10
SEQ_LEN = 10
FEAT_DIM = 20
HIDDEN = 64
LAYERS = 2


def get_domain_config(domain: str) -> dict:
    return DOMAINS.get(domain, DOMAINS["supply"])


class LSTMPriority(nn.Module):
    def __init__(self, input_dim=FEAT_DIM, hidden=HIDDEN, num_layers=LAYERS):
        super().__init__()
        self.lstm = nn.LSTM(input_dim, hidden, num_layers, batch_first=True)
        self.fc = nn.Sequential(
            nn.Linear(hidden, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid(),
        )

    def forward(self, seq):
        # seq: [batch, seq_len, input_dim] -> P(t) in [0,1]
        _, (h_n, _) = self.lstm(seq)
        return self.fc(h_n[-1])  # last layer hidden

    def predict_score(self, seq_np: np.ndarray) -> float:
        """seq_np: (seq_len, feat_dim). Returns scalar in [0,1]."""
        self.eval()
        with torch.no_grad():
            x = torch.from_numpy(seq_np).float().unsqueeze(0)
            if next(self.parameters()).is_cuda:
                x = x.cuda()
            return self.forward(x).item()


def make_dummy_sequence(urgency: float, value: float, sender_rep: float, domain_idx: int) -> np.ndarray:
    """Build (SEQ_LEN, FEAT_DIM) array for one tx + 9 dummy history txs."""
    urgency = float(urgency) if urgency is not None else 0.5
    value = float(value) if value is not None else 0.0
    sender_rep = float(sender_rep) if sender_rep is not None else 0.9
    domain_idx = int(domain_idx) if domain_idx is not None else 0
    base = np.zeros((SEQ_LEN, FEAT_DIM), dtype=np.float32)
    base[0, 0] = max(0.0, min(1.0, urgency))
    base[0, 1] = min(max(0.0, value / 1e6), 1.0)
    base[0, 2] = max(0.0, min(1.0, sender_rep))
    base[0, 3] = max(0.0, min(1.0, domain_idx / 5.0))
    seed = int(hash(urgency) % (2**32))
    if seed < 0:
        seed += 2**32
    base[0, 4:20] = np.random.RandomState(seed).rand(16).astype(np.float32)
    for i in range(1, SEQ_LEN):
        base[i] = np.random.RandomState(i).rand(FEAT_DIM).astype(np.float32) * 0.3
    return base


def get_weights_path() -> Path:
    base = Path(__file__).resolve().parent
    return base / "lstm_weights.pt"


def save_pretrained_weights(model: LSTMPriority, path: Path = None):
    path = path or get_weights_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), path)
    return path


def load_pretrained_weights(model: LSTMPriority, path: Path = None) -> LSTMPriority:
    path = path or get_weights_path()
    if path.exists():
        model.load_state_dict(torch.load(path, map_location="cpu"), strict=True)
    return model


def create_and_init_model(seed: int = 42) -> LSTMPriority:
    torch.manual_seed(seed)
    model = LSTMPriority()
    # Random init OK for demo; optionally load saved weights
    load_pretrained_weights(model)
    return model
