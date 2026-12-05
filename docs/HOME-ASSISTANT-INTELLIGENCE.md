# Home Assistant Intelligence

Discover. Understand. Optimize.

Powerline2MQTT provides optional explainable network
diagnostics through MQTT Discovery.

## Enable

Docker / standalone:

    POWERLINE_INTELLIGENCE=true

Home Assistant add-on:

    powerline_intelligence: true

The feature is disabled by default.

## Available entities

- Network health
- Network problem
- Affected adapters
- Degraded adapters
- Flapping adapters
- Missing adapters
- Recommended action
- Diagnostics fresh

Each collector has a separate intelligence device.
Existing adapter discovery identifiers are preserved.

## Freshness

Diagnostic state messages are not retained.
Unknown and learning states do not establish health.

Collector availability and message expiration
protect against obsolete readings.

Recommendations are advisory. Hardware and network
settings are not changed automatically.

## Persistence

For collectors with OBSERVABILITY_DB configured,
adaptive learning can survive process restarts.

Otherwise learning remains session-scoped.

## Disabling

Disabling intelligence removes its dedicated retained
discovery configurations after MQTT publication.

Existing adapter discovery remains independent.

## Limitations

Physical root causes are not confirmed by these
diagnostic patterns alone.

Physical runtime, broker compatibility and threshold
validation remain required.
