# Powerline Diagnostics API

A local, read-only interface for automation,
monitoring and infrastructure diagnostics.

## Enable the endpoint

Configure the existing collector with:

    OBSERVABILITY_PORT=9108

Optional persistent learning:

    OBSERVABILITY_DB=/data/observability.sqlite

No separate SDK or Python client is required.

## Request

    curl --fail http://127.0.0.1:9108/api/v1/diagnostics

## Response contract

Content-Type: application/json
Cache-Control: no-store

Schema version: 1

The response includes:

- schema_version
- node
- backend
- observed_at
- fresh
- status
- severity
- explanation
- recommendations
- evidence
- adapters
- limitations
- root_cause_confirmed

The endpoint returns HTTP 200 for a generated report,
including reports with unknown or degraded status.

HTTP success does not establish Powerline health.

Consumers must inspect freshness, status and evidence.
Unknown fields should be tolerated for compatibility.

## Security

The HTTP service binds to loopback.
It does not provide authentication.

Do not expose it directly to the LAN or internet.
Use an authenticated tunnel for remote access.

Reports contain adapter identifiers.

GET requests do not modify hardware configuration,
train baselines or acknowledge incidents.

## Compatibility

The existing topology and metrics endpoints remain
available.

The dedicated report uses the same diagnostic data as
the diagnostics object in the topology endpoint.

Thresholds and physical recommendations remain
experimental pending hardware validation.
