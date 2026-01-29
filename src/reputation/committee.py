"""
Reputation-weighted committee selection for BFT.
select_committee(tier_size, f_max=1) ensures len >= 3*f_max+1.
Scores: heuristic (stake + uptime + social_rank) blended with ML reputation scorer.
"""

import time
import random
from typing import List, Dict

# Default tier sizes (committee sizes)
TIER_SIZES = {"Tier1": 3, "Tier2": 5, "Tier3": 7}


def _ml_rep_scores(all_nodes: List[int], stake: dict, uptime_start: dict, social_rank: dict, fault_penalty: dict) -> dict:
    """Optional ML reputation; blend with heuristic. Returns node_id -> score in [0,1]."""
    try:
        from src.ml_priority.reputation_scorer import ml_reputation_scores, get_rep_model
        max_stake = max(stake.values()) or 1
        metrics = []
        for n in all_nodes:
            stake_n = stake[n] / max_stake
            uptime = time.time() - uptime_start.get(n, time.time())
            uptime_n = min(uptime / 3600.0, 1.0)
            sr = social_rank.get(n, 0.8)
            fp = fault_penalty.get(n, 0.0)
            metrics.append({"node_id": n, "stake_norm": stake_n, "uptime_norm": uptime_n, "social_rank": sr, "fault_penalty": fp, "votes_ok_norm": 1.0 - fp})
        return ml_reputation_scores(metrics)
    except Exception:
        return {}


class ReputationManager:
    def __init__(self, node_id: int, all_node_ids: List[int] = None, use_ml_reputation: bool = True):
        self.node_id = node_id
        self.all_nodes = all_node_ids or list(range(1, 22))
        self.use_ml_reputation = use_ml_reputation
        self._rep = {n: 1.0 for n in self.all_nodes}
        self._stake = {n: 100.0 + n * 10 for n in self.all_nodes}
        self._uptime_start = {n: time.time() for n in self.all_nodes}
        self._social_rank = {n: 0.8 + (n % 5) * 0.05 for n in self.all_nodes}
        self._fault_penalty = {n: 0.0 for n in self.all_nodes}

    def compute_rep(self) -> dict:
        """Reputation = blend of heuristic (stake, uptime, social_rank) and ML scorer."""
        scores = {}
        max_stake = max(self._stake.values()) or 1
        for n in self.all_nodes:
            stake_n = self._stake[n] / max_stake
            uptime = time.time() - self._uptime_start.get(n, time.time())
            uptime_n = min(uptime / 3600.0, 1.0)
            sr = self._social_rank[n]
            heuristic = 0.4 * stake_n + 0.3 * uptime_n + 0.3 * sr
            scores[n] = heuristic
        if self.use_ml_reputation:
            ml_scores = _ml_rep_scores(self.all_nodes, self._stake, self._uptime_start, self._social_rank, self._fault_penalty)
            if ml_scores:
                for n in self.all_nodes:
                    scores[n] = 0.5 * scores[n] + 0.5 * ml_scores.get(n, 0.5)
        return scores

    def select_committee(self, tier_size: int, f_max: int = 1) -> List[int]:
        """Select top tier_size by reputation; ensure >= 3*f_max+1 for BFT."""
        c = max(tier_size, 3 * f_max + 1)
        scores = self.compute_rep()
        sorted_nodes = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)
        committee = sorted_nodes[:c]
        assert len(committee) >= 3 * f_max + 1, "BFT safety: need at least 3f+1"
        return committee

    def mark_faulty(self, node_id: int):
        self._rep[node_id] = max(0.0, self._rep.get(node_id, 1.0) - 0.2)
        self._fault_penalty[node_id] = min(1.0, self._fault_penalty.get(node_id, 0) + 0.2)


def select_committee(
    tier: str,
    all_node_ids: List[int] = None,
    node_id: int = 1,
    f_max: int = 1,
) -> List[int]:
    size = TIER_SIZES.get(tier, 5)
    mgr = ReputationManager(node_id=node_id, all_node_ids=all_node_ids)
    return mgr.select_committee(size, f_max=f_max)
