"""Pure helpers for validating collector messages."""
import json
import re
from datetime import datetime


def valid_node(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]+", value) is not None


def successful_poll(payload):
    """Return a timezone-aware successful poll timestamp, or None."""
    try:
        data = json.loads(payload)
        value = data.get("last_success") if isinstance(data, dict) else None
        if not isinstance(value, str):
            return None
        result = datetime.fromisoformat(value)
        return result if result.tzinfo is not None else None
    except (ValueError, TypeError):
        return None
