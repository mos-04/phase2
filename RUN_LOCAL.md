# Run AS2-CAMTC locally (no Docker)

## 1. Prerequisites

- **Python 3.10+** with `pip`
- **Node.js 18+** with `npm`

## 2. Start the API (Terminal 1)

From the `as2-camtc` folder:

**Windows (Command Prompt or PowerShell):**
```bat
run_api.bat
```

**Or manually:**
```bat
cd as2-camtc
pip install -r requirements.txt
set PYTHONPATH=.
python main.py
```

**Linux / Mac:**
```bash
cd as2-camtc
pip install -r requirements.txt
export PYTHONPATH=.
python main.py
```

Leave this running. API will be at **http://localhost:8000**.

## 3. Start the dashboard (Terminal 2)

**Windows:**
```bat
run_dashboard.bat
```

**Or manually:**
```bat
cd as2-camtc\dashboard
npm install
npm start
```

**Linux / Mac:**
```bash
cd as2-camtc/dashboard
npm install
npm start
```

Browser should open **http://localhost:3000**. If not, open it manually.

## 4. Test the API (optional)

```bat
curl -X POST http://localhost:8000/api/submit_tx -H "Content-Type: application/json" -d "{\"domain\":\"healthcare\",\"urgency\":0.95,\"value\":100,\"sender_id\":\"alice\"}"
```

Or use the dashboard: choose domain (e.g. healthcare), urgency 0.95, click **Submit TX**.

## Summary

| What        | URL                  |
|------------|----------------------|
| API        | http://localhost:8000 |
| Dashboard  | http://localhost:3000 |

Run **API first**, then **dashboard**.
