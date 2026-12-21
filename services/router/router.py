import os
import time
import httpx
from fastapi import FastAPI

app = FastAPI()

CLUSTERS = {
    "cluster-a": {
        "url": os.getenv("CLUSTER_A_URL", "http://127.0.0.1:18081"),
        "carbon_g_per_kwh": float(os.getenv("CLUSTER_A_CARBON", "420")),
        "cost_per_1k": float(os.getenv("CLUSTER_A_COST", "0.0040")),
    },
    "cluster-b": {
        "url": os.getenv("CLUSTER_B_URL", "http://127.0.0.1:18082"),
        "carbon_g_per_kwh": float(os.getenv("CLUSTER_B_CARBON", "110")),
        "cost_per_1k": float(os.getenv("CLUSTER_B_COST", "0.0028")),
    },
}

CARBON_WEIGHT = float(os.getenv("CARBON_WEIGHT", "0.7"))
COST_WEIGHT = float(os.getenv("COST_WEIGHT", "0.3"))


def score_cluster(cfg: dict) -> float:
    carbon_norm = cfg["carbon_g_per_kwh"] / 500.0
    cost_norm = cfg["cost_per_1k"] / 0.01
    return (CARBON_WEIGHT * carbon_norm) + (COST_WEIGHT * cost_norm)


@app.get("/healthz")
def healthz():
    return {"status": "ok", "clusters": list(CLUSTERS.keys())}


@app.post("/route")
async def route(payload: dict):
    chosen_name, chosen_cfg = min(CLUSTERS.items(), key=lambda kv: score_cluster(kv[1]))
    start = time.perf_counter()
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(f"{chosen_cfg['url']}/infer", json=payload)
        resp.raise_for_status()
    elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
    return {
        "selected_cluster": chosen_name,
        "score": round(score_cluster(chosen_cfg), 4),
        "elapsed_ms": elapsed_ms,
        "backend_response": resp.json(),
    }


@app.get("/clusters")
def get_clusters():
    return {
        name: {**cfg, "score": round(score_cluster(cfg), 4)}
        for name, cfg in CLUSTERS.items()
    }


@app.post("/clusters/{cluster_name}/carbon")
def set_carbon(cluster_name: str, carbon_g_per_kwh: float):
    if cluster_name not in CLUSTERS:
        return {"error": "unknown cluster"}
    CLUSTERS[cluster_name]["carbon_g_per_kwh"] = carbon_g_per_kwh
    return {
        "cluster": cluster_name,
        "carbon_g_per_kwh": carbon_g_per_kwh,
        "score": round(score_cluster(CLUSTERS[cluster_name]), 4),
    }