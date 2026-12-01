# Experimental resilience diagnostics

The resilience update introduces:

- Optional automatic FRITZ!Box reference failover.
- Safe, structured aggregator error codes.
- Registered adapter inventory on successful snapshots.
- Persistent SQLite topology transition history.
- Reference-aware degradation comparisons.
- Collector failure and recovery diagnostics.
- Rolling topology instability indicators.

## Configuration

FRITZBOX_REFERENCE_FAILOVER=false

Enable explicitly when alternative reference selection is
desired.

SQLite topology history uses the existing optional
observability database.

GET /api/v1/topology/history

Collector recovery and instability diagnostics are exposed
in the existing local aggregate API.

## Limitations

Recovery counters are session-scoped.

Inventory is included with successfully collected snapshots.
Unavailable collectors do not provide fresh inventory.

Topology instability is only a diagnostic hint.

Repeated topology changes can have many causes, including
normal adapter additions, removals and connectivity changes.

Powerline topology alone cannot confirm Ethernet loops.
Switch telemetry, MAC movement or STP evidence would be
required for stronger diagnosis.

No automated network remediation is implemented.

No compatibility claims are made beyond validated hardware.

Production deployment and independent runtime validation
remain pending.
