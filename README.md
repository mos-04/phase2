# AS2-CAMTC Blockchain Prototype

Multi-tier PBFT blockchain with ML priority scoring, Byzantine fault tolerance, and real-time dashboard.

## Architecture

- **21 validator nodes**: Tier1=3, Tier2=5, Tier3=7, spares=6
- **Target**: 105 TPS total, Tier1 ~487ms latency
- **ML**: LSTM priority model → auto-tier transactions
- **Consensus**: Multi-tier PBFT with reputation-weighted committees
- **BFT**: f < c/3 Byzantine tolerance per tier

## Quick Start

**Full (21 nodes + dashboard):**
```bash
cd as2-camtc
docker-compose up --build
```

**Quick demo (node-1 + dashboard only):**
```bash
cd as2-camtc
docker-compose -f docker-compose.demo.yml up --build
```

- **Dashboard**: http://localhost:3000
- **API**: http://localhost:8000 (node-1)

## Demo Script

1. **Submit cardiac alert** (Tier1):
   ```bash
   curl -X POST http://localhost:8000/api/submit_tx -H "Content-Type: application/json" -d '{"domain":"healthcare","urgency":0.95,"value":100,"sender_id":"alice"}'
   ```
   → Expect Tier1, ~487ms COMMIT

2. **HFT transaction** (Tier1):
   ```bash
   curl -X POST http://localhost:8000/api/submit_tx -H "Content-Type: application/json" -d '{"domain":"finance","urgency":0.98,"value":10000,"sender_id":"hft1"}'
   ```

3. **Byzantine demo**: Use dashboard "Inject Fault" → observe recovery, no double-spend

4. **Dashboard**: View 105 TPS live graph, latency heatmap, ML scores, committee status

## API

- `POST /api/submit_tx` — Submit transaction
  - Body: `{"domain":"healthcare|finance|iot|supply|gaming","urgency":0-1,"value":number,"sender_id":string}`

- `GET /api/stats` — TPS, latency, tier counts
- `GET /api/committees` — Committee membership and quorum status
- `GET /api/ml_scores` — P(t) distribution

## Domains (ML thresholds)

| Domain    | Precision | Recall | Threshold |
|-----------|-----------|--------|-----------|
| healthcare| 0.97      | 0.93   | 0.95      |
| finance   | 0.95      | 0.90   | 0.98      |
| iot       | 0.99      | 0.89   | 0.99      |
| supply    | 0.92      | 0.88   | 0.60      |
| gaming    | 0.94      | 0.85   | 0.70      |

## Performance (target)

| Metric   | AS2-CAMTC | Ethereum | Hyperledger |
|----------|-----------|----------|-------------|
| TPS      | 105       | 15       | 65          |
| Lat(T1)  | 487ms     | 12s      | 2s          |
| Msgs/round| 83       | 1000s    | 500s       |

## ML-Dynamic Tier Classifier

Tier is assigned by an **LSTM classifier** (no fixed 0.90/0.60 thresholds). Train once to produce `tier_classifier.pth`:

```bash
cd as2-camtc
set PYTHONPATH=.
python -m src.ml_priority.train_tier_classifier
```

Weights are saved to `src/ml_priority/tier_classifier.pth`. After that, the API uses **learned** Tier1/Tier2/Tier3 boundaries. Without weights, the API falls back to the old LSTM+threshold logic.

- **Demo senders:** `alice_health` / healthcare → Tier1; `bob_hft` / finance → Tier1; `sensor_iot` / iot → Tier3 (after training).
- **API response:** `tier_probs` (e.g. [0.92, 0.05, 0.03]), `assigned_tier`, `confidence`, `latency`.

## Local run (no Docker)

```bash
pip install -r requirements.txt
set PYTHONPATH=.   # or export PYTHONPATH=. on Linux/Mac
python main.py     # API on http://localhost:8000
```

Dashboard (separate terminal):
```bash
cd dashboard && npm install && npm start   # http://localhost:3000
```

## License

MIT
