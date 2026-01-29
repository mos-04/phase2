"""
AS2-CAMTC node entrypoint: start API and (optional) P2P.
"""

import os
import uvicorn
from src.api.server import create_app

NODE_ID = int(os.environ.get("NODE_ID", "1"))
TIER = int(os.environ.get("TIER", "1"))
API_PORT = int(os.environ.get("API_PORT", "8000"))

app = create_app(node_id=NODE_ID, tier=TIER)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=API_PORT)
