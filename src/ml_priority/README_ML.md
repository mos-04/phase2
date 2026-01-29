# ML in AS2-CAMTC

Three roles of machine learning in this prototype:

## 1. Tier assignment (LSTM)

- **Where:** `lstm_priority.py`, `tier_assignment.py`
- **Input:** Tx features (urgency, value, sender_rep, domain) as a 10×20 sequence.
- **Output:** Priority score P(t) in [0,1].
- **Use:** Map score + domain thresholds → **Tier1 / Tier2 / Tier3** (committee size and latency target).

## 2. Within-tier priority (same LSTM score)

- **Where:** `assign_tier_and_priority()` returns `(tier, priority)`.
- **Use:** **Queue ordering** inside a tier: higher `priority` = process first. API returns `priority`; a priority queue can sort by it.

## 3. ML reputation (committee selection)

- **Where:** `reputation_scorer.py`, `ReputationManager.compute_rep()`
- **Input:** Per-node metrics (stake_norm, uptime_norm, social_rank, fault_penalty, votes_ok_norm).
- **Output:** ML reputation score in [0,1].
- **Use:** Blended with heuristic (0.5 heuristic + 0.5 ML) for **committee selection** (which validators run PBFT per tier).

---

Summary: **Tier + queue order** (LSTM), **committee selection** (reputation scorer).
