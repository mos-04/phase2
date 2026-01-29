"""
AS2-CAMTC validator node: ML tier assignment, reputation committees, multi-tier PBFT.
"""

import asyncio
import os
from typing import Dict

from .proto.messages import Transaction
from .consensus.tier_assignment import assign_tier_and_priority
from .consensus.pbft_tier import MultiTierPBFT, TIER_CONFIG
from .reputation.committee import ReputationManager
from .network.p2p import get_queue

THRESH = int(os.environ.get("QUEUE_THRESH", "10"))


class AS2CAMTCNode:
    def __init__(self, node_id: int, tier_role: int, all_node_ids: list = None):
        self.node_id = node_id
        self.tier_role = tier_role
        self.all_nodes = all_node_ids or list(range(1, 22))
        from .ml_priority.lstm_priority import create_and_init_model
        self.ml_model = create_and_init_model()
        self.rep_mgr = ReputationManager(node_id, self.all_nodes)
        self.pbft = MultiTierPBFT(node_id, tier=f"Tier{tier_role}" if tier_role else "Tier1", all_nodes=self.all_nodes)
        self.queues: Dict[str, asyncio.Queue] = {}
        for t in ("Tier1", "Tier2", "Tier3"):
            self.queues[t] = get_queue(t)

    async def handle_tx(self, tx: Transaction):
        tier, priority = assign_tier_and_priority(tx)
        # priority = within-tier order (higher = process first); use with a priority queue to sort by it
        queue = self.queues[tier]
        await queue.put(tx)
        if queue.qsize() > THRESH:
            tier_size = TIER_CONFIG.get(tier, TIER_CONFIG["Tier1"])["c"]
            committee = self.rep_mgr.select_committee(tier_size)  # ML reputation blended in compute_rep()
            result = await self.pbft.consensus(committee, tx, broadcast_fn=lambda *a, **k: None)
            if result != "committed":
                await self._escalate(tx)

    async def _escalate(self, tx: Transaction):
        # Meta-quorum: would trigger Tier2 meta-vote
        pass
