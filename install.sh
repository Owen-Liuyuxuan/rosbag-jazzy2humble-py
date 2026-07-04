#!/usr/bin/env bash
# Install rosbag-jazzy2humble Python deps and optional ros2 bag reindex override.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PREFIX="${HOME}/.local/bin"
CONFIG_DIR="${XDG_CONFIG_HOME:-${HOME}/.config}/rosbag-jazzy2humble"
INSTALL_ROS2_OVERRIDE=1
PIP_USER=(--user)

usage() {
    cat <<EOF
Usage: $(basename "$0") [OPTIONS]

Install Python dependencies and optionally override \`ros2 bag reindex\` with a
wrapper that also runs jazzy2humble metadata conversion in place (default on;
harmless on already-Humble bags).

Options:
  --prefix PATH              Install bin scripts here (default: ~/.local/bin)
  --no-ros2-reindex-override Do not install the ros2 bag reindex shell override
  --ros2-reindex-override    Install ros2 bag reindex override (default)
  --no-user-pip              Run pip install without --user
  -h, --help                 Show this help

After install:
  rosbag-reindex-humble <bag_dir>              # reindex + jazzy2humble in place
  rosbag-reindex-humble <bag_dir> --no-jazzy2humble   # reindex only

With override enabled, \`ros2 bag reindex <bag_dir>\` uses the same wrapper once
you open a new shell (or source the wrap file).
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --prefix)
            PREFIX="$2"
            shift 2
            ;;
        --no-ros2-reindex-override)
            INSTALL_ROS2_OVERRIDE=0
            shift
            ;;
        --ros2-reindex-override)
            INSTALL_ROS2_OVERRIDE=1
            shift
            ;;
        --no-user-pip)
            PIP_USER=()
            shift
            ;;
        -h | --help)
            usage
            exit 0
            ;;
        *)
            echo "Unknown option: $1" >&2
            usage >&2
            exit 1
            ;;
    esac
done

mkdir -p "$PREFIX" "$CONFIG_DIR"

echo "==> Installing Python dependencies"
python3 -m pip install "${PIP_USER[@]}" -r "${SCRIPT_DIR}/requirements.txt"

install_wrapper() {
    local name="$1"
    local dest="${PREFIX}/${name}"

    cat >"$dest" <<EOF
#!/usr/bin/env bash
export JAZZY2HUMBLE_ROOT="${SCRIPT_DIR}"
exec "${SCRIPT_DIR}/bin/rosbag-reindex-humble" "\$@"
EOF
    chmod +x "$dest"
    echo "    installed ${dest}"
}

echo "==> Installing rosbag-reindex-humble"
install_wrapper "rosbag-reindex-humble"

if [[ "$INSTALL_ROS2_OVERRIDE" -eq 1 ]]; then
    echo "==> Installing ros2 bag reindex override"
    cp "${SCRIPT_DIR}/bin/ros2-reindex-wrap.sh" "${CONFIG_DIR}/ros2-reindex-wrap.sh"

    MARK_BEGIN="# >>> rosbag-jazzy2humble ros2 reindex override >>>"
    MARK_END="# <<< rosbag-jazzy2humble ros2 reindex override <<<"
    SNIPPET="${MARK_BEGIN}
# Route \`ros2 bag reindex\` through rosbag-reindex-humble (reindex + jazzy2humble).
[[ -f \"${CONFIG_DIR}/ros2-reindex-wrap.sh\" ]] && source \"${CONFIG_DIR}/ros2-reindex-wrap.sh\"
${MARK_END}"

    install_shell_snippet() {
        local rc="$1"
        [[ -f "$rc" ]] || return 0
        if grep -qF "$MARK_BEGIN" "$rc" 2>/dev/null; then
            echo "    already configured in $rc"
            return 0
        fi
        printf '\n%s\n' "$SNIPPET" >>"$rc"
        echo "    appended override snippet to $rc"
    }

    install_shell_snippet "${HOME}/.bashrc"
    install_shell_snippet "${HOME}/.zshrc"

    echo
    echo "ros2 bag reindex override is enabled for new shells."
    echo "Current shell: source \"${CONFIG_DIR}/ros2-reindex-wrap.sh\""
else
    echo "==> Skipping ros2 bag reindex override (--no-ros2-reindex-override)"
fi

if [[ ":${PATH}:" != *":${PREFIX}:"* ]]; then
    echo
    echo "Note: add ${PREFIX} to PATH if needed:"
    echo "  export PATH=\"${PREFIX}:\$PATH\""
fi

echo
echo "Done. Example:"
echo "  rosbag-reindex-humble rosbags/<bag_id>/"
if [[ "$INSTALL_ROS2_OVERRIDE" -eq 1 ]]; then
    echo "  ros2 bag reindex rosbags/<bag_id>/   # after sourcing wrap or opening a new shell"
fi
