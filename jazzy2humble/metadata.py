"""Transform rosbag2 metadata.yaml from Jazzy to Humble-compatible format."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from jazzy2humble.qos import convert_offered_qos_profiles, is_humble_qos_string

JAZZY_ONLY_TOPIC_KEYS = ("type_description_hash",)
JAZZY_ONLY_ROOT_KEYS = ("ros_distro",)


def _needs_qos_conversion(raw: Any) -> bool:
    if raw is None or raw == "":
        return False
    if isinstance(raw, list):
        return True
    if isinstance(raw, str):
        return not is_humble_qos_string(raw)
    if isinstance(raw, dict):
        return True
    return False


def transform_topic_metadata(topic_metadata: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """Return transformed topic metadata and whether QoS was changed."""
    changed = False
    result = dict(topic_metadata)

    for key in JAZZY_ONLY_TOPIC_KEYS:
        if key in result:
            del result[key]
            changed = True

    raw_qos = result.get("offered_qos_profiles")
    if _needs_qos_conversion(raw_qos):
        result["offered_qos_profiles"] = convert_offered_qos_profiles(raw_qos)
        changed = True
    elif isinstance(raw_qos, list):
        result["offered_qos_profiles"] = convert_offered_qos_profiles(raw_qos)
        changed = True

    return result, changed


def transform_metadata(metadata: dict[str, Any]) -> tuple[dict[str, Any], dict[str, int]]:
    """Transform loaded metadata.yaml content."""
    stats = {"topics_qos_converted": 0, "topics_stripped": 0, "root_fields_removed": 0}
    result = dict(metadata)

    bag_info = result.get("rosbag2_bagfile_information")
    if not isinstance(bag_info, dict):
        raise ValueError("metadata.yaml missing rosbag2_bagfile_information root key")

    for key in JAZZY_ONLY_ROOT_KEYS:
        if key in bag_info:
            del bag_info[key]
            stats["root_fields_removed"] += 1

    if "custom_data" in bag_info:
        bag_info.pop("custom_data")
        stats["root_fields_removed"] += 1

    topics = bag_info.get("topics_with_message_count", [])
    if not isinstance(topics, list):
        raise ValueError("topics_with_message_count must be a list")

    new_topics = []
    for entry in topics:
        if not isinstance(entry, dict):
            new_topics.append(entry)
            continue

        topic_meta = entry.get("topic_metadata", {})
        if not isinstance(topic_meta, dict):
            new_topics.append(entry)
            continue

        new_topic_meta, changed = transform_topic_metadata(topic_meta)
        new_entry = dict(entry)
        new_entry["topic_metadata"] = new_topic_meta
        new_topics.append(new_entry)

        if changed:
            stats["topics_qos_converted"] += 1
        if any(k in topic_meta for k in JAZZY_ONLY_TOPIC_KEYS):
            stats["topics_stripped"] += 1

    bag_info["topics_with_message_count"] = new_topics
    result["rosbag2_bagfile_information"] = bag_info
    return result, stats


def metadata_needs_conversion(metadata: dict[str, Any]) -> bool:
    bag_info = metadata.get("rosbag2_bagfile_information", {})
    if any(key in bag_info for key in JAZZY_ONLY_ROOT_KEYS):
        return True
    if "custom_data" in bag_info:
        return True

    for entry in bag_info.get("topics_with_message_count", []):
        topic_meta = entry.get("topic_metadata", {})
        if any(key in topic_meta for key in JAZZY_ONLY_TOPIC_KEYS):
            return True
        raw_qos = topic_meta.get("offered_qos_profiles")
        if _needs_qos_conversion(raw_qos):
            return True
    return False


def load_metadata(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError(f"{path} does not contain a YAML mapping")
    return data


def dump_metadata(metadata: dict[str, Any], path: Path) -> None:
    with path.open("w", encoding="utf-8") as f:
        yaml.safe_dump(
            metadata,
            f,
            default_flow_style=False,
            sort_keys=False,
            allow_unicode=True,
            width=1000,
        )


def convert_metadata_file(
    input_path: Path,
    output_path: Path,
    *,
    force: bool = False,
) -> dict[str, int]:
    metadata = load_metadata(input_path)
    if not force and not metadata_needs_conversion(metadata):
        if input_path.resolve() != output_path.resolve():
            output_path.write_text(input_path.read_text(encoding="utf-8"), encoding="utf-8")
        return {
            "topics_qos_converted": 0,
            "topics_stripped": 0,
            "root_fields_removed": 0,
            "skipped": 1,
        }

    transformed, stats = transform_metadata(metadata)
    dump_metadata(transformed, output_path)
    stats["skipped"] = 0
    return stats
