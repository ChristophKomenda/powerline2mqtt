# Adapter stability diagnostics (experimental)

Powerline2MQTT reports adapter-specific observation
stability through the existing topology API.

## Detection

- Two consecutive successful snapshots without an
  adapter confirm its observed disappearance.
- A subsequent observation completes an interruption.
- Three completed interruptions within 15 minutes
  trigger a flapping indication.
- Old interruption events expire automatically.

## Safety and interpretation

Collector failures, ambiguous reference identities,
reference changes and stale observation gaps reset
confirmation and continuity.

An absent adapter is not proof of a physical outage.
Flapping is an observation pattern, not proof of an
Ethernet loop or electrical interference.

Zero and missing PHY estimates are not interpreted
as adapter disappearance.

## Compatibility

- Existing topology fields are preserved.
- Existing MQTT discovery identities remain unchanged.
- No new dependencies or configuration variables.
- No network configuration changes.
- State is session-scoped and bounded to 256 adapters.

Thresholds require validation on physical networks.
The existing aggregate topology instability indicator
remains independent.
