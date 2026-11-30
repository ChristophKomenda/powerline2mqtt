# HACS companion validation

- Raspberry Pi 5 / Debian, Home Assistant Container 2026.11.1 (custom BLE image).
- Existing FRITZ!Box collector detected three physical adapters.
- 14 CI checks passed on the initial companion PR including Hassfest and HACS validation.
- Config flow created one pi5 entry; watchdog unique ID pi5_collector_stale.
- Collector stop and restart: operator confirmed problem and recovery states.
- HA restart: no companion-specific traceback identified; production watchdog verified healthy via REST API.
- Collector pause/resume: three adapters detected again; pause alone did not isolate MQTT availability.
- Separate synthetic MQTT node: online plus fresh timestamp -> off; no further samples and no offline publication -> on; fresh timestamp -> off. Verified via HA REST states.
- Operator confirmed no duplicate production sensors and removed the synthetic test entry.

Scope: companion only. HAOS runtime, independent users and FRITZ!Box TX/RX direction remain unverified. No container redistribution approval is implied.
