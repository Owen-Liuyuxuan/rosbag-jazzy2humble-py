"""QoS profile conversion between Jazzy (string enums) and Humble (integer enums)."""

from __future__ import annotations

from typing import Any

import yaml

# RMW QoS policy integers used by Humble rosbag2 (see rmw/types.h).
HISTORY = {
    "system_default": 0,
    "keep_last": 1,
    "keep_all": 2,
    "unknown": 3,
}

RELIABILITY = {
    "system_default": 0,
    "reliable": 1,
    "best_effort": 2,
}

DURABILITY = {
    "system_default": 0,
    "transient_local": 1,
    "volatile": 2,
}

LIVELINESS = {
    "system_default": 0,
    "automatic": 1,
    "manual_by_topic": 2,
}

ENUM_FIELDS = {
    "history": HISTORY,
    "reliability": RELIABILITY,
    "durability": DURABILITY,
    "liveliness": LIVELINESS,
}

DEFAULT_DURATION = {"sec": 9223372036, "nsec": 854775807}


def _to_int(value: Any, mapping: dict[str, int]) -> int:
    if isinstance(value, bool):
        raise ValueError(f"unexpected bool for QoS enum: {value}")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        key = value.strip().lower()
        if key in mapping:
            return mapping[key]
        if key.isdigit():
            return int(key)
        raise ValueError(f"unknown QoS enum value: {value!r}")
    raise TypeError(f"unsupported QoS enum type: {type(value)!r}")


def normalize_profile(profile: dict[str, Any]) -> dict[str, Any]:
    """Convert string enum fields to Humble integer values."""
    normalized = dict(profile)
    for field, mapping in ENUM_FIELDS.items():
        if field in normalized:
            normalized[field] = _to_int(normalized[field], mapping)
    return normalized


def parse_offered_qos_profiles(raw: Any) -> list[dict[str, Any]] | None:
    """Parse Jazzy/Humble/hybrid offered_qos_profiles into profile dicts."""
    if raw is None or raw == "":
        return None

    if isinstance(raw, list):
        return [dict(item) for item in raw if isinstance(item, dict)]

    if isinstance(raw, dict):
        return [dict(raw)]

    if isinstance(raw, str):
        stripped = raw.strip()
        if not stripped:
            return None
        parsed = yaml.safe_load(stripped)
        if parsed is None:
            return None
        if isinstance(parsed, list):
            return [dict(item) for item in parsed if isinstance(item, dict)]
        if isinstance(parsed, dict):
            return [dict(parsed)]
        raise ValueError(f"unexpected QoS YAML content: {type(parsed)!r}")

    raise TypeError(f"unsupported offered_qos_profiles type: {type(raw)!r}")


def profile_to_humble_string(profile: dict[str, Any]) -> str:
    """Serialize one QoS profile in the compact string format Humble rosbag2 expects."""
    p = normalize_profile(profile)
    deadline = p.get("deadline", DEFAULT_DURATION)
    lifespan = p.get("lifespan", DEFAULT_DURATION)
    lease = p.get("liveliness_lease_duration", DEFAULT_DURATION)
    avoid = p.get("avoid_ros_namespace_conventions", False)

    lines = [
        f"- history: {p['history']}",
        f"  depth: {p['depth']}",
        f"  reliability: {p['reliability']}",
        f"  durability: {p['durability']}",
        "  deadline:",
        f"    sec: {deadline['sec']}",
        f"    nsec: {deadline['nsec']}",
        "  lifespan:",
        f"    sec: {lifespan['sec']}",
        f"    nsec: {lifespan['nsec']}",
        f"  liveliness: {p['liveliness']}",
        "  liveliness_lease_duration:",
        f"    sec: {lease['sec']}",
        f"    nsec: {lease['nsec']}",
        f"  avoid_ros_namespace_conventions: {str(avoid).lower()}",
    ]
    return "\n".join(lines)


def is_humble_qos_string(raw: str) -> bool:
    """Return True when the quoted-string QoS already uses integer enums."""
    profiles = parse_offered_qos_profiles(raw)
    if not profiles:
        return True
    profile = profiles[0]
    for field in ENUM_FIELDS:
        if field not in profile:
            continue
        value = profile[field]
        if isinstance(value, str) and not value.isdigit():
            return False
    return True


def convert_offered_qos_profiles(raw: Any) -> str:
    """Convert any Jazzy/hybrid QoS representation to a Humble string."""
    profiles = parse_offered_qos_profiles(raw)
    if not profiles:
        return ""
    # Jazzy may repeat profiles for multiple publishers on one topic; Humble keeps one.
    return profile_to_humble_string(profiles[0])
