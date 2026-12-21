import os, time
from fastapi import FastAPI

app = FastAPI()
CLUSTER_NAME = os.getenv("CLUSTER_NAME", "unknown")
BASE_LATENCY_MS = int(os.getenv("BASE_LATENCY_MS", "50"))

@app.get("/healthz")
def healthz():
    return {"status": "ok", "cluster": CLUSTER_NAME}

@app.post("/infer")
def infer(payload: dict):
    time.sleep(BASE_LATENCY_MS / 1000.0)
    return {"cluster": CLUSTER_NAME, "response": f"[{CLUSTER_NAME}] {payload.get('prompt', '')}"}