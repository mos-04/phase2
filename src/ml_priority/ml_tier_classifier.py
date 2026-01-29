"""
ML-DYNAMIC TIER CLASSIFIER: LSTM learns Tier1/Tier2/Tier3 from tx sequences — NO FIXED THRESHOLDS.
Output: class probabilities [P(Tier1), P(Tier2), P(Tier3)] and assigned tier from argmax.
"""

import torch
import torch.nn as nn
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional

SEQ_LEN = 10
FEAT_DIM = 20
TIER_NAMES = ["Tier1", "Tier2", "Tier3"]


class TierClassifier(nn.Module):
    """LSTM learns Tier1/Tier2/Tier3 from tx sequences - NO FIXED THRESHOLDS."""

    def __init__(self, input_dim=FEAT_DIM, hidden=64, num_layers=2, num_classes=3):
        super().__init__()
        self.lstm = nn.LSTM(input_dim, hidden, num_layers=num_layers, batch_first=True)
        self.fc = nn.Sequential(
            nn.Linear(hidden, 32),
            nn.ReLU(),
            nn.Linear(32, num_classes),
        )
        self.num_classes = num_classes

    def forward(self, seq):
        # seq: [batch, 10, 20]
        lstm_out, (h_n, c_n) = self.lstm(seq)
        last_hidden = h_n[-1]
        logits = self.fc(last_hidden)
        probs = torch.softmax(logits, dim=1)
        return probs


def get_weights_path() -> Path:
    return Path(__file__).resolve().parent / "tier_classifier.pth"


_model: Optional[TierClassifier] = None


def get_classifier() -> TierClassifier:
    global _model
    if _model is None:
        _model = TierClassifier()
        path = get_weights_path()
        if path.exists():
            state = torch.load(path, map_location="cpu")
            _model.load_state_dict(state, strict=True)
        _model.eval()
    return _model


def predict_tier(tx_seq: np.ndarray) -> Dict:
    """
    tx_seq: array shape (1, 10, 20) or (10, 20) — sequence of 10 txs × 20 features.
    Returns: tier (Tier1/2/3), probs [P(T1), P(T2), P(T3)], confidence (max prob).
    """
    model = get_classifier()
    if tx_seq.ndim == 2:
        tx_seq = tx_seq[np.newaxis, ...]
    tx_seq = np.asarray(tx_seq, dtype=np.float32)
    if tx_seq.shape[1] != SEQ_LEN or tx_seq.shape[2] != FEAT_DIM:
        # Pad or trim to (1, 10, 20)
        seq = np.zeros((1, SEQ_LEN, FEAT_DIM), dtype=np.float32)
        r, c = min(tx_seq.shape[1], SEQ_LEN), min(tx_seq.shape[2], FEAT_DIM)
        seq[0, :r, :c] = tx_seq[0, :r, :c] if tx_seq.ndim == 3 else tx_seq[:r, :c]
        tx_seq = seq
    with torch.no_grad():
        x = torch.from_numpy(tx_seq).float()
        probs = model(x)
        probs_np = probs[0].numpy()
    tier_idx = int(probs_np.argmax())
    return {
        "tier": TIER_NAMES[tier_idx],
        "probs": probs_np.tolist(),
        "confidence": float(probs_np.max()),
    }


# Sender history cache: fake 10-tx sequences per sender for demo (no real persistence)
_sender_history: Dict[str, np.ndarray] = {}

# Domain/sender patterns for synthetic sequences (urgency-like, value-like, rep-like, domain-like + noise)
def _generate_critical_seq() -> np.ndarray:
    """Cardiac / critical → high urgency, high value → Tier1."""
    base = np.array([0.95, 0.1, 0.9, 0.95], dtype=np.float32)
    seq = np.zeros((SEQ_LEN, FEAT_DIM), dtype=np.float32)
    seq[:, :4] = np.random.normal(base, 0.05, (SEQ_LEN, 4)).astype(np.float32)
    seq = np.clip(seq, 0, 1)
    seq[:, 4:] = np.random.rand(SEQ_LEN, FEAT_DIM - 4).astype(np.float32) * 0.3
    return seq


def _generate_hft_seq() -> np.ndarray:
    """HFT → very high urgency, high value → Tier1."""
    base = np.array([0.98, 0.15, 0.95, 0.98], dtype=np.float32)
    seq = np.zeros((SEQ_LEN, FEAT_DIM), dtype=np.float32)
    seq[:, :4] = np.random.normal(base, 0.03, (SEQ_LEN, 4)).astype(np.float32)
    seq = np.clip(seq, 0, 1)
    seq[:, 4:] = np.random.rand(SEQ_LEN, FEAT_DIM - 4).astype(np.float32) * 0.2
    return seq


def _generate_routine_seq() -> np.ndarray:
    """Routine IoT / supply → low urgency → Tier3."""
    base = np.array([0.2, 0.01, 0.5, 0.1], dtype=np.float32)
    seq = np.zeros((SEQ_LEN, FEAT_DIM), dtype=np.float32)
    seq[:, :4] = np.random.normal(base, 0.1, (SEQ_LEN, 4)).astype(np.float32)
    seq = np.clip(seq, 0, 1)
    seq[:, 4:] = np.random.rand(SEQ_LEN, FEAT_DIM - 4).astype(np.float32) * 0.4
    return seq


def predict_tier_for_tx(tx) -> Dict:
    """
    Get sender history from tx (sender_id, domain), run classifier, return tier, probs, confidence.
    """
    payload = getattr(tx, "payload", tx)
    sender_id = getattr(payload, "sender_id", None) or (payload.get("sender_id", "unknown") if isinstance(payload, dict) else "unknown")
    domain = getattr(payload, "domain", None) or (payload.get("domain", "supply") if isinstance(payload, dict) else "supply")
    seq = get_sender_history(str(sender_id), str(domain))
    return predict_tier(seq)


def get_sender_history(sender_id: str, domain: str = "") -> np.ndarray:
    """
    Return (1, 10, 20) sequence for classifier. Uses cached fake pattern per sender.
    Keys like alice_health, bob_hft, sensor_iot get domain-specific patterns; else random.
    """
    key = (sender_id or "").strip().lower()
    if key not in _sender_history:
        if "health" in key or "alice" in key or domain == "healthcare":
            _sender_history[key] = _generate_critical_seq()
        elif "hft" in key or "bob" in key or domain == "finance":
            _sender_history[key] = _generate_hft_seq()
        elif "sensor" in key or "iot" in key or domain == "iot":
            _sender_history[key] = _generate_routine_seq()
        else:
            _sender_history[key] = np.random.rand(SEQ_LEN, FEAT_DIM).astype(np.float32)
    return _sender_history[key][np.newaxis, :, :]
