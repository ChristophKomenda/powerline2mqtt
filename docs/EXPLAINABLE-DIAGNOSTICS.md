# Explainable Powerline diagnostics

The existing local topology endpoint includes an
additive diagnostics object:

    GET /api/v1/topology

## Diagnostic report

- schema_version
- node and backend
- observation timestamp and freshness
- overall status and severity
- adapter-specific assessments
- measurement evidence
- explanations and recommendations
- explicit root-cause uncertainty

## Interpretation

Healthy means no significant reduction relative to
the learned reference. It does not establish absolute
network health.

A missing adapter was absent from successful
observations. Physical outage is not established.

Flapping describes repeated observed disappearance
and recovery.

Combined instability indicates both sustained link
degradation and repeated interruptions.

Stale collector data and ambiguous reference
observations produce unknown assessments.

## Compatibility

- Existing topology fields remain available.
- Existing MQTT discovery identities remain unchanged.
- No additional dependencies.
- No SDK.
- No automatic remediation or network changes.

Reports contain adapter identifiers and should remain
on the local host or within secured tunnels.

Thresholds and recommendations require additional
physical runtime validation.

## Dedicated REST API

See [Diagnostics API](DIAGNOSTICS-API.md) for the standalone report endpoint.
