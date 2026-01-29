"""
P2P and queues: minimal in-process queues for demo.
Real deployment would use TCP/gRPC between nodes.
"""

import asyncio
from typing import Dict, Any, Optional
from collections import deque

# In-memory queues per tier (per node)
queues: Dict[str, asyncio.Queue] = {}


def get_queue(tier: str) -> asyncio.Queue:
    if tier not in queues:
        queues[tier] = asyncio.Queue(maxsize=10000)
    return queues[tier]


class P2PClient:
    """Placeholder: in demo we don't send to other nodes over network."""

    def __init__(self, node_id: int, peers: list):
        self.node_id = node_id
        self.peers = peers

    async def broadcast(self, msg: dict, path: str = "/message"):
        # No-op for single-node demo
        pass

    async def send_to(self, node_id: int, msg: dict):
        pass


async def start_p2p_server(host: str, port: int, handler) -> asyncio.Server:
    """Placeholder: return a no-op server so startup doesn't fail."""
    return None
