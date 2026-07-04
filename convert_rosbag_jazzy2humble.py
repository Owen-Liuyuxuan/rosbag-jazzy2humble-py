#!/usr/bin/env python3
"""CLI: convert rosbag2 metadata.yaml from Jazzy to Humble-compatible format."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from jazzy2humble.metadata import convert_metadata_file, metadata_needs_conversion, load_metadata


def _is_metadata_file(path: Path) -> bool:
    name = path.name.lower()
    return name.endswith(".yaml") or name.endswith(".yml") or "metadata" in name


def _resolve_bag_dir(path: Path) -> Path:
    path = path.resolve()
    if path.is_file():
        if not _is_metadata_file(path):
            raise SystemExit(f"expected metadata.yaml or bag directory, got file: {path}")
        return path.parent
    if not path.is_dir():
        raise SystemExit(f"path does not exist: {path}")
    metadata = path / "metadata.yaml"
    if not metadata.is_file():
        raise SystemExit(f"no metadata.yaml in {path}")
    return path


def _resolve_input_metadata(path: Path) -> Path:
    path = path.resolve()
    if path.is_file():
        return path
    metadata = _resolve_bag_dir(path) / "metadata.yaml"
    return metadata


def _default_output(bag_dir: Path, in_place: bool) -> Path:
    if in_place:
        return bag_dir / "metadata.yaml"
    return bag_dir / "metadata_humble.yaml"


def convert_bag(
    bag_dir: Path,
    *,
    input_metadata: Path | None,
    output_name: str | None,
    in_place: bool,
    backup: bool,
    force: bool,
) -> dict[str, int]:
    bag_dir = _resolve_bag_dir(bag_dir if bag_dir.is_dir() else bag_dir.parent)
    input_path = input_metadata or (bag_dir / "metadata.yaml")
    output_path = bag_dir / (output_name or _default_output(bag_dir, in_place).name)

    needs_conversion = force or metadata_needs_conversion(load_metadata(input_path))
    if in_place and backup and needs_conversion and input_path.name == "metadata.yaml":
        backup_path = input_path.with_suffix(".yaml.bak_jazzy")
        if not backup_path.exists():
            shutil.copy2(input_path, backup_path)
            print(f"backup: {backup_path}")

    stats = convert_metadata_file(input_path, output_path, force=force)
    return stats


def find_bags(root: Path) -> list[Path]:
    root = root.resolve()
    if (root / "metadata.yaml").is_file():
        return [root]

    bags = sorted(p.parent for p in root.rglob("metadata.yaml"))
    # Drop nested metadata files when a parent bag dir already matched.
    return [p for p in bags if not any(p != other and p.is_relative_to(other) for other in bags)]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Convert rosbag2 metadata.yaml from Jazzy to Humble-compatible format. "
            "Inspired by https://github.com/NeonVector/rosbag_converter_jazzy2humble"
        )
    )
    parser.add_argument(
        "path",
        type=Path,
        help="rosbag directory or metadata.yaml file",
    )
    parser.add_argument(
        "--batch",
        action="store_true",
        help="treat path as a root directory and convert every bag under it",
    )
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="overwrite metadata.yaml instead of writing metadata_humble.yaml",
    )
    parser.add_argument(
        "--output",
        metavar="NAME",
        help="output metadata filename (default: metadata_humble.yaml or metadata.yaml with --in-place)",
    )
    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="skip metadata.yaml.bak_jazzy backup when using --in-place",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="convert even if metadata already looks Humble-compatible",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="only report whether conversion is needed; exit 1 if yes",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    bag_dirs = find_bags(args.path) if args.batch else [_resolve_bag_dir(args.path)]
    if not bag_dirs:
        print(f"no bags found under {args.path}", file=sys.stderr)
        return 1

    if args.check:
        needs = [bag for bag in bag_dirs if metadata_needs_conversion(load_metadata(bag / "metadata.yaml"))]
        for bag in needs:
            print(bag)
        return 1 if needs else 0

    converted = 0
    skipped = 0
    for bag_dir in bag_dirs:
        input_metadata = _resolve_input_metadata(args.path) if not args.batch else (bag_dir / "metadata.yaml")
        stats = convert_bag(
            bag_dir,
            input_metadata=input_metadata if not args.batch else None,
            output_name=args.output,
            in_place=args.in_place,
            backup=not args.no_backup,
            force=args.force,
        )
        if stats.get("skipped"):
            skipped += 1
            print(f"skip (already humble): {bag_dir}")
            continue

        converted += 1
        out_name = args.output or ("metadata.yaml" if args.in_place else "metadata_humble.yaml")
        print(
            f"converted: {bag_dir} -> {out_name} "
            f"(qos={stats['topics_qos_converted']}, stripped={stats['topics_stripped']})"
        )

    print(f"done: converted={converted}, skipped={skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
