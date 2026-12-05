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
