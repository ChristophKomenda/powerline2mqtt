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
