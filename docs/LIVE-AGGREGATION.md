# Live multi-collector monitoring (experimental)

Run a separate read-only aggregator on a Linux host. Each collector must have a unique NODE_ID and OBSERVABILITY_PORT enabled. The aggregator never modifies routes, MQTT, adapter settings or Home Assistant entities. It binds only to loopback and accepts only explicitly configured loopback URLs. For remote collectors use an authenticated SSH tunnel, for example (adjust account and host):

```sh
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:19108:127.0.0.1:9108 admin@192.168.178.26
```

In another terminal on the aggregator host, from the repository root:

```sh
python3 -m powerline2mqtt.live \
  --source pi-main=http://127.0.0.1:9108/api/v1/topology \
  --source pi-secondary=http://127.0.0.1:19108/api/v1/topology
curl http://127.0.0.1:9109/api/v1/aggregate
curl http://127.0.0.1:9109/metrics
```

Replace source names with the actual collector NODE_IDs. Synchronize clocks. A failed or expired source is excluded from merged data, not treated as an adapter outage. Duplicate MAC observations retain provenance; links are not averaged. Topology changes count differences between consecutive successful observations per collector, including after outages; counters reset on restart. No live HA entities, automatic remote discovery, persistent history or HAOS UI options are added by this stage. Protect access to the host and tunnels: responses contain MAC addresses. Prometheus must run on the same host/network namespace or access the loopback endpoint through a secured tunnel. Never expose the endpoint publicly. Runtime validation on real collectors remains required.
