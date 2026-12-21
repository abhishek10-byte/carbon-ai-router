# Carbon- & Cost-Aware Multi-Cluster AI Inference Platform

## What It Does
Routes AI inference requests between two local Kubernetes (kind) clusters based on a weighted carbon and cost score:

- **cluster-a** (ID 1): Higher baseline carbon/latency (inference-mock on port 18081)
- **cluster-b** (ID 2): Lower baseline carbon/latency (inference-mock on port 18082)
- **Networking & Observability**: Cilium CNI + Hubble Relay/UI on both clusters
- **Router**: FastAPI service (services/router/router.py) on 127.0.0.1:8001

## Scoring Formula
score = 0.7 * (carbon_g_per_kwh / 500) + 0.3 * (cost_per_1k / 0.01) (lower score wins)

## Verified Test
1. Default state routed to cluster-b (score: 0.238).
2. Updated cluster-b carbon to 490 g/kWh (score: 0.77), and /route shifted to cluster-a (score: 0.708).
