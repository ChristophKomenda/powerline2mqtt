# Changelog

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


## 0.2.1 – HACS packaging

- Correct companion brand image dimensions.
- Update checkout actions to Node.js 24.
- No collector, HAOS or watchdog behavior changes.

## 0.2.0 – Home Assistant companion

- Optional MQTT freshness watchdog with UI setup and HACS packaging.
- Collector and HAOS app remain at their existing versions.
- See docs/HACS-VALIDATION.md for scope and limitations.

## 0.1.0-rc.5

- Reorganize dual-backend documentation, setup, compatibility, troubleshooting and FAQ.
- Align collector and HAOS version metadata.
- Record RC.4 validation; no monitoring behavior changes.
- Long-term stability, TX/RX direction and HAOS runtime validation remain pending.



## 0.1.0-rc.4 - Experimental FRITZ!Box backend

### Added

- Optional FRITZ!Box TR-064 and Mesh API backend.
- Routed-network Powerline adapter discovery.
- Reference-relative Powerline link rates.
- Configurable reference adapter MAC address.
- FRITZ!Box firmware and connectivity monitoring.
- Experimental HAOS configuration options.
- Backend parser and discovery compatibility tests.

### Compatibility

- Existing HomePlug backend remains the default.
- MQTT identifiers remain based on node ID and MAC address.
- Existing runtime and polling behavior are retained.

### Validation

- Raspberry Pi 5 ARM64 Docker build successful.
- Three physical Powerline adapters detected.
- Home Assistant MQTT entities updated successfully.
- TX/RX direction semantics and HAOS runtime remain
  subject to further validation.


## 0.1.0-rc.3

- Add native Home Assistant OS app icon and logo.
- Align HAOS and collector version metadata.
- No collector behavior changes.
- HAOS runtime validation remains pending.

## 0.1.0-rc.2
- Monotonic polling schedule; MQTT events no longer trigger early hardware scans.
- Five-second retry after scan or publication failure and grace for an isolated scan failure.
- Five additional bridge diagnostics; no replay of stale adapter samples.
- Scheduler and failure-policy unit tests, project logo and upgrade/rollback guidance.
- Runtime and HAOS validation remain pending.

## 0.1.0-rc.1
- Refresh discovery on Home Assistant birth messages.
- Add MQTT discovery origin metadata.
- Avoid rewriting unchanged adapter cache.
- Experimental HAOS source-build app and CI builds.
- Release validation checklist.

## 0.1.0-alpha.3
- Cache discovery payloads; refresh on MQTT reconnection or poll failure.
- Require two successful missing-adapter observations before marking it offline.
- Recover from corrupt persisted adapter cache.
- Add runtime regression tests and non-publishing multi-platform build checks.
- Improve README navigation and compatibility guidance.

## 0.1.0-alpha.2
- Stable alpha.1 MQTT identities with manufacturer hints, icons and diagnostic metadata.
- Adapter connectivity binary sensors and five bridge diagnostics.
- Initial scan retry after five seconds; additional discovery regression tests.
- Documentation and gated multi-platform container publishing workflow.

## 0.1.0-alpha.1
- Initial collector, Docker Compose, topology parser and MQTT discovery.
- Validated on Raspberry Pi 5 with three adapters and 18 Home Assistant sensors.
