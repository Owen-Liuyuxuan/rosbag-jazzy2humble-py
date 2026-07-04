# rosbag-jazzy2humble-py

Python tool to make **ROS 2 Jazzy** rosbags playable on **ROS 2 Humble** by converting `metadata.yaml` only. MCAP and sqlite3 message data are never rewritten.

**Repository:** https://github.com/Owen-Liuyuxuan/rosbag-jazzy2humble-py

## Relation to NeonVector/rosbag_converter_jazzy2humble

This project is a **Python reimplementation** of the problem solved by [NeonVector/rosbag_converter_jazzy2humble](https://github.com/NeonVector/rosbag_converter_jazzy2humble/tree/main). That upstream tool is a single-file C++ program that rewrites Jazzy `metadata.yaml` into Humble-compatible form.

| | [NeonVector/rosbag_converter_jazzy2humble](https://github.com/NeonVector/rosbag_converter_jazzy2humble) | **rosbag-jazzy2humble-py** (this repo) |
|---|---|---|
| Language | C++ (`g++` compile per use) | Python 3.10+ |
| YAML handling | Line-oriented text rewrite | Proper `PyYAML` parse/transform |
| Hybrid MCAP bags | Not documented | Supported (Humble layout + Jazzy QoS strings inside) |
| Batch / check modes | No | `--batch`, `--check` |
| In-place + backup | Manual rename | `--in-place` with `metadata.yaml.bak_jazzy` |
| Reindex integration | No | `rosbag-reindex-humble` + optional `ros2 bag reindex` override |
| Already-Humble bags | Rewrites anyway | Skips cleanly (no-op) |

QoS integer enum mapping matches the C++ reference tool and Humble `rosbag2_transport` encoding. When Jazzy stores multiple publisher QoS profiles per topic, **only the first profile is kept** — same behavior as the C++ converter.

## Background: why Humble cannot play Jazzy bags

Rosbags recorded on ROS 2 Jazzy often fail on Humble with:

```text
Exception on parsing info file: yaml-cpp: error at line ... bad conversion
```

The root cause is incompatible `metadata.yaml` styles ([rosbag2#1476](https://github.com/ros2/rosbag2/pull/1476)):

1. **`offered_qos_profiles`** — Jazzy uses expanded YAML lists and human-readable enum names (`keep_last`, `reliable`, …). Humble expects a single quoted string with integer RMW values (`1`, `1`, …).
2. **Jazzy-only fields** — `type_description_hash`, `ros_distro`, `custom_data` are absent from Humble metadata.
3. **Hybrid bags** — Some pipelines (e.g. Web.Auto MCAP downloads) keep the Humble quoted-string layout but embed Jazzy string enums inside the string. Humble's parser still fails.

This tool fixes (1)–(3) by rewriting metadata only.

## What it changes

| Jazzy / hybrid | Humble |
|----------------|--------|
| Expanded `offered_qos_profiles:` YAML list | Single quoted string with `\n`-separated fields |
| String QoS enums (`keep_last`, `reliable`, …) | Integer RMW enum values |
| `type_description_hash:` per topic | removed |
| `ros_distro: jazzy`, `custom_data:` | removed |

## Requirements

- Python 3.10+
- PyYAML (`pip install -r requirements.txt`)
- ROS 2 Humble sourced (for `ros2 bag play` / `rosbag-reindex-humble` only)

## Installation

Clone and run the install script:

```bash
git clone https://github.com/Owen-Liuyuxuan/rosbag-jazzy2humble-py.git
cd rosbag-jazzy2humble-py
./install.sh
```

`install.sh`:

- installs Python dependencies (`PyYAML`)
- installs `rosbag-reindex-humble` to `~/.local/bin` (override with `--prefix`)
- by default, hooks `ros2 bag reindex` in new shells to run reindex **and** jazzy2humble in place (harmless on already-Humble bags)

```bash
# Skip the ros2 bag reindex shell override
./install.sh --no-ros2-reindex-override

# Custom install prefix
./install.sh --prefix ~/bin
```

Manual pip-only install:

```bash
python3 -m pip install -r requirements.txt
```

## Quick start

### Reindex + convert (recommended)

After `./install.sh`, regenerate scrambled or missing metadata and convert in one step:

```bash
source /opt/ros/humble/setup.bash

rosbag-reindex-humble /path/to/bag/
# or, with the shell override enabled:
ros2 bag reindex /path/to/bag/
```

This runs `ros2 bag reindex` then `convert_rosbag_jazzy2humble.py --in-place`. On bags that are already Humble-compatible, the conversion step is a no-op.

Reindex only:

```bash
rosbag-reindex-humble /path/to/bag/ --no-jazzy2humble
```

### Convert metadata only

Convert one bag (writes `metadata_humble.yaml` next to the original):

```bash
python3 convert_rosbag_jazzy2humble.py /path/to/bag/
```

Overwrite `metadata.yaml` in place (creates `metadata.yaml.bak_jazzy` first when conversion is needed):

```bash
python3 convert_rosbag_jazzy2humble.py /path/to/bag/ --in-place
```

Batch-convert every bag under a directory:

```bash
python3 convert_rosbag_jazzy2humble.py /path/to/rosbags/ --batch --in-place
```

Check which bags need conversion (exit `0` = all OK, `1` = at least one needs work):

```bash
python3 convert_rosbag_jazzy2humble.py /path/to/rosbags/ --batch --check
```

Play on Humble:

```bash
source /opt/ros/humble/setup.bash
ros2 bag play /path/to/bag/ --clock -p
```

If you used `metadata_humble.yaml` without `--in-place`, rename it to `metadata.yaml` (rosbag2 only reads `metadata.yaml`).

## CLI reference

```
convert_rosbag_jazzy2humble.py <path> [options]

positional:
  path                  rosbag directory or metadata.yaml file

options:
  --batch               convert every bag under path
  --in-place            overwrite metadata.yaml (backup: metadata.yaml.bak_jazzy)
  --output NAME         custom output filename
  --no-backup           skip backup when using --in-place
  --force               convert even if metadata looks Humble-compatible
  --check               report bags needing conversion; exit 1 if any
```

```
rosbag-reindex-humble <bag_dir> [-s STORAGE] [--no-jazzy2humble]
```

## QoS enum mapping

Matches Humble `rosbag2_transport` and [NeonVector/rosbag_converter_jazzy2humble](https://github.com/NeonVector/rosbag_converter_jazzy2humble):

| Policy | Jazzy string | Humble int |
|--------|--------------|------------|
| history | `keep_last` | `1` |
| history | `keep_all` | `2` |
| history | `unknown` | `3` |
| reliability | `reliable` | `1` |
| reliability | `best_effort` | `2` |
| durability | `transient_local` | `1` |
| durability | `volatile` | `2` |
| liveliness | `automatic` | `1` |
| liveliness | `manual_by_topic` | `2` |

## Project layout

```
rosbag-jazzy2humble-py/
├── README.md
├── LICENSE
├── requirements.txt
├── install.sh
├── convert_rosbag_jazzy2humble.py   # CLI entry point
├── jazzy2humble/
│   ├── qos.py                       # QoS enum conversion
│   └── metadata.py                  # metadata.yaml transform
└── bin/
    ├── rosbag-reindex-humble        # reindex + in-place convert
    └── ros2-reindex-wrap.sh         # optional ros2() shell hook
```

## Limitations

- Keeps the **first** QoS profile when Jazzy stores multiple publisher profiles per topic (same as the C++ tool).
- Does not downgrade `metadata.yaml` version 9 → 5; Humble rosbag2 may still reject other v9-only fields.
- Converted bags are intended for **Humble playback**, not round-tripping back to Jazzy (same caveat as the C++ tool).
- `ros2 bag reindex` override is installed via shell snippets in `~/.bashrc` / `~/.zshrc`; use `--no-ros2-reindex-override` if you prefer not to modify shell startup files.

## License

Apache License 2.0 — see [LICENSE](LICENSE).

Concept and QoS mapping derived from [NeonVector/rosbag_converter_jazzy2humble](https://github.com/NeonVector/rosbag_converter_jazzy2humble) (Apache-2.0).
