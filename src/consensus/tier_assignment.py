"""
Tier assignment: ML-Dynamic Tier Classifier (no fixed thresholds) when weights exist;
otherwise fallback to LSTM score + domain thresholds.
"""

from ..ml_priority.lstm_priority import (
    create_and_init_model,
    make_dummy_sequence,
    get_domain_config,
    DOMAINS,
)
from ..ml_priority.ml_tier_classifier import get_weights_path, predict_tier_for_tx
import numpy as np

# Fallback: fixed thresholds (only used when classifier not trained)
TIERS = {
    "Tier1": {"score_min": 0.90, "latency_ms": 500, "committee_size": 3},
    "Tier2": {"score_min": 0.60, "latency_ms": 3000, "committee_size": 5},
    "Tier3": {"score_min": 0.00, "latency_ms": 10000, "committee_size": 7},
}

_lstm_model = None


def _get_lstm_model():
    global _lstm_model
    if _lstm_model is None:
        _lstm_model = create_and_init_model()
    return _lstm_model


def _tx_to_features(tx) -> tuple:
    payload = getattr(tx, "payload", tx)
    u = float(getattr(payload, "urgency", None) or (payload.get("urgency", 0.5) if isinstance(payload, dict) else 0.5))
    v = float(getattr(payload, "value", None) or (payload.get("value", 0) if isinstance(payload, dict) else 0))
    sender = getattr(payload, "sender_id", payload.get("sender_id", "unknown"))
    domain = getattr(payload, "domain", payload.get("domain", "supply"))
    domain_list = list(DOMAINS.keys())
    domain_idx = domain_list.index(domain) if domain in domain_list else 0
    sender_rep = 0.8 + (hash(sender) % 100) / 500.0
    return u, min(v / 1e6, 1.0), sender_rep, domain_idx


def _assign_tier_fallback(tx) -> tuple:
    """Old path: LSTM score + fixed thresholds."""
    try:
        model = _get_lstm_model()
        u, v, rep, domain_idx = _tx_to_features(tx)
        seq = make_dummy_sequence(u, v, rep, domain_idx)
        p_score = model.predict_score(seq)
    except Exception:
        payload = getattr(tx, "payload", tx)
        u = getattr(payload, "urgency", None) or (payload.get("urgency", 0.5) if isinstance(payload, dict) else 0.5)
        p_score = float(u) if u is not None else 0.5
    domain = getattr(getattr(tx, "payload", tx), "domain", None) or (tx.get("domain", "supply") if isinstance(tx, dict) else "supply")
    cfg = get_domain_config(domain)
    thresh = cfg.get("thresh", 0.6)
    effective = min(float(p_score), 0.99)
    if effective >= max(0.90, thresh - 0.05):
        tier = "Tier1"
    elif effective >= max(0.60, thresh - 0.2):
        tier = "Tier2"
    else:
        tier = "Tier3"
    return tier, round(float(p_score), 4)


def assign_tier(tx) -> str:
    tier, _ = assign_tier_and_priority(tx)
    return tier


def assign_tier_and_priority(tx) -> tuple:
    """
    Use ML-Dynamic Tier Classifier if tier_classifier.pth exists (learned boundaries);
    else fallback to LSTM + fixed thresholds.
    Returns (tier, priority). priority = classifier confidence or LSTM score.
    """
    if get_weights_path().exists():
        try:
            result = predict_tier_for_tx(tx)
            return result["tier"], round(result["confidence"], 4)
        except Exception:
            pass
    return _assign_tier_fallback(tx)


def predict_tier_with_probs(tx) -> dict:
    """
    Always use classifier if available; return tier, probs, confidence for API.
    If classifier not trained, returns tier and probs from one-hot of fallback tier.
    """
    if get_weights_path().exists():
        try:
            return predict_tier_for_tx(tx)
        except Exception:
            pass
    tier, priority = _assign_tier_fallback(tx)
    idx = ["Tier1", "Tier2", "Tier3"].index(tier)
    probs = [0.0, 0.0, 0.0]
    probs[idx] = 1.0
    return {"tier": tier, "probs": probs, "confidence": float(priority)}
