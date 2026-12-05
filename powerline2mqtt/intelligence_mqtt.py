"""MQTT Discovery payloads for optional intelligence diagnostics."""

from .discovery import ORIGIN


FIELDS = {
    "network_health": ("Network health", None),
    "affected_adapters": ("Affected adapters", None),
    "degraded_adapters": ("Degraded adapters", None),
    "flapping_adapters": ("Flapping adapters", None),
    "missing_adapters": ("Missing adapters", None),
    "recommended_action": ("Recommended action", None),
    "network_problem": ("Network problem", "problem"),
    "diagnostics_fresh": ("Diagnostics fresh", None),
}

BINARY = {"network_problem", "diagnostics_fresh"}

AFFECTED = {
    "degraded",
    "flapping",
    "missing",
    "combined_instability",
}


def summarize(report):
    """Expose concise states without adapter identifiers."""

    fresh = report.get("fresh") is True
    status = report.get("status", "unknown")

    adapters = report.get("adapters", []) if fresh else []
    states = [item.get("status") for item in adapters]

    known = fresh and status != "unknown"

    problem = (
        "ON" if any(s in AFFECTED for s in states)
        else "OFF" if status == "healthy" and fresh
        else None
    )

    recommendations = report.get("recommendations", [])

    return {
        "network_health": status if fresh else "unknown",
        "affected_adapters": (
            sum(s in AFFECTED for s in states)
            if known else None
        ),
        "degraded_adapters": (
            sum(
                s in {"degraded", "combined_instability"}
                for s in states
            ) if known else None
        ),
        "flapping_adapters": (
            sum(
                s in {"flapping", "combined_instability"}
                for s in states
            ) if known else None
        ),
        "missing_adapters": (
            states.count("missing") if known else None
        ),
        "recommended_action": (
            recommendations[0][:255]
            if recommendations else "Check collector availability."
        ),
        "network_problem": problem,
        "diagnostics_fresh": "ON" if fresh else "OFF",
    }


def discovery_configs(node, prefix, interval):
    """Use a separate device and stable additive identifiers."""

    ident = f"powerline2mqtt_{node}_intelligence"
    base = f"powerline2mqtt/{node}"

    device = {
        "identifiers": [ident],
        "name": f"Powerline Intelligence ({node})",
        "manufacturer": "Powerline2MQTT",
        "model": "Network diagnostics",
    }

    configs = {}

    for key, (name, device_class) in FIELDS.items():
        component = "binary_sensor" if key in BINARY else "sensor"
        unique_id = f"{ident}_{key}"

        payload = {
            "name": name,
            "unique_id": unique_id,
            "state_topic": f"{base}/intelligence/state",
            "value_template": (
                "{{ value_json." + key + " }}"
            ),
            "availability_topic": f"{base}/availability",
            "payload_available": "online",
            "payload_not_available": "offline",
            "expire_after": max(30, interval * 3),
            "device": device,
            "origin": ORIGIN,
        }

        if device_class:
            payload["device_class"] = device_class

        if key in BINARY:
            payload["payload_on"] = "ON"
            payload["payload_off"] = "OFF"

        # Unknown assessments must not be interpreted as healthy.
        if key not in {"network_health", "diagnostics_fresh",
                       "recommended_action"}:
            payload["availability"] = [
                {
                    "topic": f"{base}/availability",
                    "payload_available": "online",
                    "payload_not_available": "offline",
                },
                {
                    "topic": f"{base}/intelligence/state",
                    "value_template": (
                        "{{ 'online' if value_json."
                        + key
                        + " is not none else 'offline' }}"
                    ),
                    "payload_available": "online",
                    "payload_not_available": "offline",
                },
            ]

            payload["availability_mode"] = "all"
            payload.pop("availability_topic", None)
            payload.pop("payload_available", None)
            payload.pop("payload_not_available", None)

        topic = f"{prefix}/{component}/{unique_id}/config"
        configs[topic] = payload

    return configs


def publish_diagnostics(pub, observation, node, prefix, interval,
                        enabled=True, cache=None):
    """Publish discovery and non-retained diagnostic state."""

    import json

    configs = discovery_configs(node, prefix, interval)

    if not enabled:
        for topic in configs:
            pub(topic, "", retain=True)
        return

    for topic, payload in configs.items():
        if cache is not None:
            cache.publish(topic, payload, pub)
        else:
            pub(
                topic,
                json.dumps(payload, allow_nan=False),
                retain=True,
            )

    report = observation.current()["diagnostics"]

    pub(
        f"powerline2mqtt/{node}/intelligence/state",
        json.dumps(summarize(report), allow_nan=False),
        retain=False,
    )
