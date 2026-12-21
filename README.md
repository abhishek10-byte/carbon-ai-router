# Carbon- & Cost-Aware Multi-Cluster AI Inference Platform (eBPF Zero-Trust)

A cloud-native inference routing platform that dynamically selects between Kubernetes clusters (`cluster-a` and `cluster-b`) using a weighted carbon-intensity and cost formula, enforces L7 zero-trust policies via Cilium/eBPF, and exports Prometheus-compatible telemetry.

## Routing Formula

Lower score wins:

    score = 0.7 * (carbon_g_per_kwh / 500) + 0.3 * (cost_per_1k / 0.01)

- **Defaults:** `cluster-a` (`320 g/kWh`, `$0.008/1k`) vs. `cluster-b` (`110 g/kWh`, `$0.005/1k`)
- **Dynamic updates:** `POST /clusters/{cluster_name}/carbon`
- **Optional live refresh:** `POST /carbon/refresh` (safely falls back when `CARBON_API_URL` is unset)

## Quickstart

1. Start the router and Prometheus stack: `docker compose up -d --build`
2. Health check: `GET http://127.0.0.1:8001/health`
3. Route a prompt: `POST http://127.0.0.1:8001/route` with `{"prompt":"hello"}`
4. Metrics:
   - JSON: `http://127.0.0.1:8001/metrics`
   - Prometheus format: `http://127.0.0.1:8001/metrics/prom`
   - Prometheus targets UI: `http://127.0.0.1:9090/targets`

## Verified Security & Observability

- **eBPF Zero-Trust (`k8s/zero-trust-policy.yaml`):** `inference-zero-trust` `CiliumNetworkPolicy` applied across both Kind clusters; verified `POST /infer` succeeds while unauthorized in-cluster `GET /` requests time out/drop.
- **Live Scraping:** Prometheus scrapes `carbon-ai-router` (`UP`) and queries `router_requests_total`, `router_score_sum`, and `router_carbon_g_per_kwh`.
- **CI Validation (`.github/workflows/ci.yml`):** Automated `py_compile` syntax check and YAML manifest validation on `main`.
