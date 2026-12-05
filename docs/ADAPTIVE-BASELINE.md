# Adaptive link quality (experimental)

The local topology API includes additive per-direction
quality information for observed Powerline links.

## Assessment states

- learning: collecting ten valid initial measurements.
- healthy: no confirmed significant reduction.
- suspected_degradation: one or two consecutive
  measurements below 60% of the learned reference.
- degraded: three or more consecutive low measurements.
- unknown: missing or invalid measurement.

The reference is the median of up to 60 accepted
measurements. Measurements below 80% of the reference
are excluded from baseline learning.

Baselines are isolated by reference adapter, remote
adapter and measurement direction.

Missing links, invalid values and stale observation
gaps interrupt degradation confirmation.

## Limitations

- Experimental thresholds require physical validation.
- Initial learning does not establish absolute link health.
- State is session-scoped and resets on process restart.
- Slow degradation can influence the learned reference.
- PHY estimates are not application throughput.
- FRITZ!Box direction semantics remain experimental.
- Diagnosis does not establish a physical root cause.

Existing MQTT identities and previous-sample degradation
semantics are unchanged.

No network configuration is modified.

## Optional persistent learning

When OBSERVABILITY_DB is configured, adaptive learning
state is stored in the existing SQLite database.

- No new dependencies or configuration variables.
- Separate state per node, backend, reference, remote
  adapter and measurement direction.
- Up to 512 directional baselines per collector scope.
- Up to 60 accepted samples per baseline.
- Baselines expire seven days after the last valid
  measurement of the corresponding link.
- Consecutive degradation counters are not restored.
- Invalid samples do not refresh baseline age.
- Persistence-specific failures fall back to memory.
- Existing history tables and MQTT identities remain
  unchanged.

Persistence does not make an otherwise unavailable
observability database fully fault tolerant.

The database contains adapter identifiers and should
remain private. Back up persistent data before upgrades.

The session-scoped limitation above applies when
OBSERVABILITY_DB is not configured.

Physical threshold validation remains pending.
