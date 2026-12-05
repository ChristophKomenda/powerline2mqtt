## 0.4.0-rc.1

### Intelligence & Diagnostics

- Adaptive reference-aware link quality baselines.
- Optional persistent SQLite learning.
- Advanced adapter flapping detection.
- Explainable diagnostics and actionable recommendations.
- Dedicated /api/v1/diagnostics endpoint.
- Eight optional MQTT intelligence entities.
- Home Assistant OS intelligence configuration support.
- SQLite lifecycle and telemetry robustness improvements.

### Validation

- 185 regression tests passed on the feature-freeze baseline.
- Synthetic Docker and HAOS image validation passed.
- Native HAOS, AMD64 and physical long-term validation remain pending.

This version is an experimental release candidate.

## 0.3.0-beta.3

### Added

- Optional automatic FRITZ!Box reference adapter failover.
- Deterministic alternative reference selection.
- Automatic preferred-reference recovery.
- Structured and sanitized aggregator error codes.
- Registered active and inactive adapter inventory.
- Persistent SQLite topology transition history.
- Local read-only topology history endpoint.
- Reference-aware link degradation comparisons.
- Collector failure and recovery diagnostics.
- Rolling topology instability indicators.
- Native HAOS reference failover configuration.

### Compatibility

- Automatic reference failover remains disabled by default.
- Existing MAC-based MQTT device identifiers are retained.
- Docker and HAOS collector source parity is maintained.
- No automatic network configuration or pairing changes.

### Validation

- Resilience pull requests #15 through #20 passed CI.
- Additional HAOS configuration regression tests.
- Isolated read-only FRITZ!Box hardware test executed.
- Exact release commit validation required before publication.

### Limitations

- Experimental prerelease.
- Topology instability is not proof of an Ethernet loop.
- TX/RX direction verification remains pending.
- Recovery counters are session-scoped.
- Inventory requires a successful collection.
- Full HAOS and AMD64 runtime validation remains pending.
- Long-term stability and physical reference recovery
  require additional validation.

## 0.3.0-beta.2

### Fixed

- Reconcile retained MQTT discovery across backend changes.
- Remove obsolete and unsupported sensor configurations.
- Preserve identifiers for supported entities.
- Distinguish hardware model from chipset information.
- Restore discovery when capabilities become available.
- Retry unsuccessful discovery removals.
- Maintain Docker and HAOS implementation parity.

### Validation

- 58 unit and regression tests passed for PR #12.
- All 14 PR CI checks passed.
- Production validation of discovery cleanup pending.

## 0.1.0-rc.3

- Add native HAOS app icon and logo.
- Preserve existing monitoring behavior.
- Experimental HAOS runtime validation remains pending.

## 0.1.0-rc.2

- Same scheduling, failure recovery and bridge diagnostics as the Docker collector.
- Experimental; HAOS runtime validation pending.

# Changelog

## 0.1.0-rc.1
Initial experimental HAOS packaging; runtime validation pending.
