import os
import time
import httpx
from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

app = FastAPI(title="Carbon- & Cost-Aware AI Router")

CLUSTERS = {
    "cluster-a": {
        "url": os.getenv("CLUSTER_A_URL", "http://127.0.0.1:18081/infer"),
        "carbon_g_per_kwh": 320.0,
        "cost_per_1k": 0.008,
    },
    "cluster-b": {
        "url": os.getenv("CLUSTER_B_URL", "http://127.0.0.1:18082/infer"),
        "carbon_g_per_kwh": 110.0,
        "cost_per_1k": 0.005,
    },
}

METRICS = {
    name: {"requests": 0, "total_score": 0.0}
    for name in CLUSTERS
}

class RouteRequest(BaseModel):
    prompt: str

def score_cluster(cfg: dict) -> float:
    carbon_norm = cfg["carbon_g_per_kwh"] / 500.0
    cost_norm = cfg["cost_per_1k"] / 0.01
    return round(0.7 * carbon_norm + 0.3 * cost_norm, 4)

@app.post("/clusters/{cluster_name}/carbon")
def update_carbon(cluster_name: str, carbon_g_per_kwh: float):
    if cluster_name not in CLUSTERS:
        return {"error": "unknown cluster"}
    CLUSTERS[cluster_name]["carbon_g_per_kwh"] = carbon_g_per_kwh
    return {
        "cluster": cluster_name,
        "carbon_g_per_kwh": carbon_g_per_kwh,
        "score": score_cluster(CLUSTERS[cluster_name]),
    }

@app.post("/route")
async def route_request(req: RouteRequest):
    best_name = min(CLUSTERS, key=lambda k: score_cluster(CLUSTERS[k]))
    best_cfg = CLUSTERS[best_name]
    best_score = score_cluster(best_cfg)

    start = time.perf_counter()
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(best_cfg["url"], json={"prompt": req.prompt})
        resp.raise_for_status()
        backend_data = resp.json()

    METRICS[best_name]["requests"] += 1
    METRICS[best_name]["total_score"] = round(
        METRICS[best_name]["total_score"] + best_score, 4
    )

    return {
        "selected_cluster": best_name,
        "score": best_score,
        "elapsed_ms": round((time.perf_counter() - start) * 1000, 1),
        "backend_response": backend_data,
    }

@app.get("/metrics")
def get_metrics():
    return {
        "clusters": METRICS,
        "current_carbon": {k: v["carbon_g_per_kwh"] for k, v in CLUSTERS.items()},
    }

@app.get("/metrics/prom", response_class=PlainTextResponse)
def get_metrics_prom():
    lines = [
        "# HELP router_requests_total Total routed inference requests per cluster",
        "# TYPE router_requests_total counter",
    ]
    for name, data in METRICS.items():
        lines.append(f'router_requests_total{{cluster="{name}"}} {data["requests"]}')

    lines += [
        "# HELP router_score_sum Cumulative routing score per cluster",
        "# TYPE router_score_sum counter",
    ]
    for name, data in METRICS.items():
        lines.append(f'router_score_sum{{cluster="{name}"}} {data["total_score"]}')

    lines += [
        "# HELP router_carbon_g_per_kwh Current carbon intensity per cluster",
        "# TYPE router_carbon_g_per_kwh gauge",
    ]
    for name, cfg in CLUSTERS.items():
        lines.append(f'router_carbon_g_per_kwh{{cluster="{name}"}} {cfg["carbon_g_per_kwh"]}')

    return "\n".join(lines) + "\n"