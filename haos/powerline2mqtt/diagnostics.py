"""Explainable, read-only Powerline diagnostics."""

from .observability_types import finite_positive


MESSAGES = {
    "healthy": (
        "ok",
        "No significant reduction from the learned reference.",
        "Continue monitoring normal link behavior.",
    ),
    "learning": (
        "info",
        "The link is still establishing its reference.",
        "Allow additional successful measurements.",
    ),
    "suspected_degradation": (
        "info",
        "A possible link quality reduction was observed.",
        "Wait for additional observations before changing the setup.",
    ),
    "degraded": (
        "warning",
        "A sustained reduction from the learned reference was observed.",
        "Check adapter placement and potential interference sources.",
    ),
    "flapping": (
        "warning",
        "Repeated adapter disappearance and recovery was observed.",
        "Check power, Ethernet connections and adapter placement.",
    ),
    "missing": (
        "error",
        "The adapter was absent from consecutive observations.",
        "Check adapter power and connectivity.",
    ),
    "suspected_missing": (
        "info",
        "The adapter was absent from a recent observation.",
        "Wait for confirmation from additional successful scans.",
    ),
    "combined_instability": (
        "error",
        "Sustained degradation and repeated interruptions were observed.",
        "Inspect connectivity and possible interference sources.",
    ),
    "unknown": (
        "unknown",
        "Current evidence is insufficient for a reliable assessment.",
        "Check collector availability and measurement freshness.",
    ),
}


def assessment(status, evidence):
    severity, explanation, recommendation = MESSAGES[status]

    return {
        "status": status,
        "severity": severity,
        "explanation": explanation,
        "recommendations": [recommendation],
        "evidence": evidence,
        "root_cause_confirmed": False,
    }


def direction_evidence(link, direction):
    quality = link.get("quality", {}).get(direction, {})

    current = finite_positive(link.get(direction))
    baseline = finite_positive(quality.get("baseline_mbps"))

    reduction = None

    if current is not None and baseline is not None:
        ratio = current / baseline

        if 0 <= ratio <= 1:
            reduction = round((1 - ratio) * 100, 1)

    return {
        "direction": direction,
        "status": quality.get("status", "unknown"),
        "current_mbps": current,
        "baseline_mbps": baseline,
        "reduction_percent": reduction,
        "consecutive_bad_samples": quality.get(
            "consecutive_bad_samples", 0
        ),
        "direction_verified": (
            link.get("direction_verified") is True
        ),
    }


def adapter_diagnosis(mac, links, stability):
    directions = []

    for link in links:
        directions.extend(
            direction_evidence(link, direction)
            for direction in ("tx", "rx")
        )

    statuses = {item["status"] for item in directions}

    stability_status = stability.get("status", "unknown")

    flapping = stability.get("flapping_detected") is True
    degraded = "degraded" in statuses

    if stability_status == "missing":
        status = "missing"

    elif degraded and flapping:
        status = "combined_instability"

    elif flapping:
        status = "flapping"

    elif degraded:
        status = "degraded"

    elif stability_status == "suspected_missing":
        status = "suspected_missing"

    elif "suspected_degradation" in statuses:
        status = "suspected_degradation"

    elif not directions or "unknown" in statuses:
        status = "unknown"

    elif "learning" in statuses:
        status = "learning"

    elif statuses == {"healthy"}:
        status = "healthy"

    else:
        status = "unknown"

    evidence = {
        "directions": directions,
        "stability_status": stability_status,
        "completed_interruptions": stability.get(
            "completed_interruptions", 0
        ),
        "consecutive_missing_samples": stability.get(
            "consecutive_missing_samples", 0
        ),
    }

    return {
        "adapter": mac,
        **assessment(status, evidence),
    }


def diagnose(snapshot):
    """Build a deterministic report from a collector snapshot."""

    report = {
        "schema_version": 1,
        "node": snapshot.get("node"),
        "backend": snapshot.get("backend"),
        "observed_at": snapshot.get("observed_at"),
        "fresh": snapshot.get("fresh") is True,
        "adapters": [],
        "limitations": [
            "PHY estimates are not application throughput.",
            "Observed disappearance is not proof of physical outage.",
            "A physical root cause is not established by this report.",
        ],
    }

    if not report["fresh"]:
        report.update(assessment("unknown", {}))
        return report

    links_by_adapter = {}

    for link in snapshot.get("links", []):
        mac = link.get("remote")

        if mac:
            links_by_adapter.setdefault(mac, []).append(link)

    stability = snapshot.get("stability", {})

    if stability.get("status") != "observed":
        report.update(assessment("unknown", {}))
        return report

    stability_by_adapter = {
        row["mac"]: row
        for row in stability.get("adapters", [])
    }

    adapters = sorted(
        set(links_by_adapter) | set(stability_by_adapter)
    )

    for mac in adapters:
        report["adapters"].append(
            adapter_diagnosis(
                mac,
                links_by_adapter.get(mac, []),
                stability_by_adapter.get(mac, {}),
            )
        )

    order = (
        "combined_instability",
        "missing",
        "flapping",
        "degraded",
        "suspected_missing",
        "suspected_degradation",
        "unknown",
        "learning",
        "healthy",
    )

    statuses = {
        item["status"] for item in report["adapters"]
    }

    status = next(
        (item for item in order if item in statuses),
        "unknown",
    )

    counts = {}

    for item in report["adapters"]:
        value = item["status"]
        counts[value] = counts.get(value, 0) + 1

    report.update(
        assessment(
            status,
            {
                "adapter_count": len(adapters),
                "status_counts": counts,
            },
        )
    )

    return report
