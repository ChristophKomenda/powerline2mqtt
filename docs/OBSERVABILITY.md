# Experimental local observability

The optional collector outputs preserve existing MQTT discovery identities. No new dependencies are required.

Set `OBSERVABILITY_PORT=9108` for a loopback-only HTTP listener (`/metrics`, `/api/v1/topology`). Set `OBSERVABILITY_DB=/data/observability.sqlite` for SQLite snapshot history and `OBSERVABILITY_RETENTION_DAYS=7` for retention. Both outputs are disabled by default. History contains MAC addresses; protect the data directory. Retention runs on successful samples; SQLite may retain allocated disk space.

Prometheus can scrape `127.0.0.1:9108` when running in the same network namespace. For remote scraping use a separately secured proxy; do not expose the API publicly. The included Grafana dashboard uses a Prometheus datasource. Each collector remains independent; use distinct Prometheus target labels for multiple collectors. This does not deduplicate overlapping networks.

Topology describes reference-relative observations, not a complete physical mesh. FRITZ!Box direction remains experimental. Zero or missing PHY estimates are treated as unknown. Degradation means a greater than 50% reduction from the preceding successful observation, not a long-term baseline or measured throughput. Stale data is excluded from exported link metrics after three poll intervals. MQTT connectivity currently gates polling as before.

## Compatibility

- HomePlug AV/AV2: existing backend, model-dependent.
- FRITZ!Box: experimental existing backend.
- TP-Link and Strong: previously observed; no universal model guarantee.
- Devolo, AVM, NETGEAR and others: report model, hardware revision, firmware, backend and sanitized observations to establish compatibility.
- G.hn: unsupported.

Capability flags describe observed data, not guaranteed protocol support. Further work: backend registry, verified vendor database, full mesh topology, multi-agent deduplication, long-term anomaly detection, and native HA diagnostics. No new hardware compatibility is claimed by this change.
