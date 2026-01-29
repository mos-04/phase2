"""Protobuf-like message definitions for AS2-CAMTC (Python dataclasses for simplicity)."""

from dataclasses import dataclass, field
from typing import List, Optional
import time
import uuid


@dataclass
class TxPayload:
    domain: str
    urgency: float
    value: float
    sender_id: str
    extra: dict = field(default_factory=dict)

    def to_dict(self):
        return {"domain": self.domain, "urgency": self.urgency, "value": self.value, "sender_id": self.sender_id, **self.extra}


@dataclass
class Transaction:
    tx_id: str
    payload: TxPayload
    created_at: float = field(default_factory=time.time)

    def to_dict(self):
        return {"tx_id": self.tx_id, "payload": self.payload.to_dict(), "created_at": self.created_at}

    @classmethod
    def from_dict(cls, d: dict) -> "Transaction":
        p = d.get("payload", d)
        # Coerce to correct types (e.g. from JSON string numbers)
        def _float(x):
            if x is None: return 0.5
            try: return float(x)
            except (TypeError, ValueError): return 0.5
        def _str(x):
            if x is None: return "unknown"
            return str(x)
        payload = TxPayload(
            domain=_str(p.get("domain", "supply")),
            urgency=_float(p.get("urgency", 0.5)),
            value=_float(p.get("value", 0)),
            sender_id=_str(p.get("sender_id", "unknown")),
            extra={k: v for k, v in (p.items() if hasattr(p, "items") else []) if k not in ("domain", "urgency", "value", "sender_id")},
        )
        return cls(tx_id=d.get("tx_id", str(uuid.uuid4())), payload=payload, created_at=d.get("created_at", time.time()))


@dataclass
class PrePrepare:
    view: int
    seq: int
    tx: Transaction
    digest: str = ""

    def to_dict(self):
        return {"view": self.view, "seq": self.seq, "tx": self.tx.to_dict(), "digest": self.digest}


@dataclass
class Prepare:
    view: int
    seq: int
    node_id: int
    digest: str

    def to_dict(self):
        return {"view": self.view, "seq": self.seq, "node_id": self.node_id, "digest": self.digest}


@dataclass
class Commit:
    view: int
    seq: int
    node_id: int
    digest: str

    def to_dict(self):
        return {"view": self.view, "seq": self.seq, "node_id": self.node_id, "digest": self.digest}


@dataclass
class CommitResult:
    committed: bool
    view: int
    seq: int
    digest: str
    tier: str
    latency_ms: float

    def to_dict(self):
        return {
            "committed": self.committed,
            "view": self.view,
            "seq": self.seq,
            "digest": self.digest,
            "tier": self.tier,
            "latency_ms": self.latency_ms,
        }
