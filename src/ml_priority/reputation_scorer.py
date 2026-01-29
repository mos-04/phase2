"""
ML reputation scorer: node metrics → reputation score.
Blended with heuristic (stake, uptime, social_rank) in ReputationManager for committee selection.
"""

import torch
import torch.nn as nn
import numpy as np
from pathlib import Path
from typing import List, Dict

# Input per node: [stake_norm, uptime_norm, social_rank, fault_penalty, recent_votes_ok_norm]
REP_FEAT_DIM = 5


class ReputationScorer(nn.Module):
    def __init__(self, input_dim=REP_FEAT_DIM, hidden=16):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden),
            nn.ReLU(),
            nn.Linear(hidden, 1),
            nn.Sigmoid(),
        )

    def forward(self, x):
        return self.net(x).squeeze(-1)

    def score(self, x_np: np.ndarray) -> float:
        self.eval()
        with torch.no_grad():
            x = torch.from_numpy(x_np).float().unsqueeze(0)
            if next(self.parameters()).is_cuda:
                x = x.cuda()
            return self.forward(x).item()


_model = None


def get_rep_model():
    global _model
    if _model is None:
        torch.manual_seed(456)
        _model = ReputationScorer()
        path = Path(__file__).resolve().parent / "reputation_scorer.pt"
        if path.exists():
            _model.load_state_dict(torch.load(path, map_location="cpu"), strict=True)
    return _model


def node_features(stake_norm: float, uptime_norm: float, social_rank: float, fault_penalty: float, votes_ok_norm: float = 1.0) -> np.ndarray:
    return np.array([
        max(0, min(1, stake_norm)),
        max(0, min(1, uptime_norm)),
        max(0, min(1, social_rank)),
        max(0, min(1, fault_penalty)),
        max(0, min(1, votes_ok_norm)),
    ], dtype=np.float32)


def ml_reputation_scores(node_metrics: List[Dict]) -> Dict[int, float]:
    """
    node_metrics: list of {"node_id": int, "stake_norm": float, "uptime_norm": float, "social_rank": float, "fault_penalty": float, "votes_ok_norm": float}
    Returns dict node_id -> ML reputation in [0,1].
    """
    model = get_rep_model()
    out = {}
    for m in node_metrics:
        nid = m["node_id"]
        x = node_features(
            m.get("stake_norm", 0.5),
            m.get("uptime_norm", 0.5),
            m.get("social_rank", 0.8),
            m.get("fault_penalty", 0.0),
            m.get("votes_ok_norm", 1.0),
        )
        try:
            out[nid] = model.score(x)
        except Exception:
            out[nid] = 0.5
    return out
