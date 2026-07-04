# Source this file to route `ros2 bag reindex` through rosbag-reindex-humble.
# Installed by install.sh when --ros2-reindex-override is enabled.

if [[ -n "${ROS2_REINDEX_WRAP_LOADED:-}" ]]; then
    return 0 2>/dev/null || exit 0
fi
ROS2_REINDEX_WRAP_LOADED=1

_rosbag_reindex_humble_cmd() {
    if command -v rosbag-reindex-humble >/dev/null 2>&1; then
        command rosbag-reindex-humble "$@"
        return $?
    fi
    echo "ros2 bag reindex wrapper: rosbag-reindex-humble not in PATH" >&2
    return 127
}

ros2() {
    if [[ $# -ge 2 && "$1" == bag && "$2" == reindex ]]; then
        shift 2
        _rosbag_reindex_humble_cmd "$@"
        return $?
    fi
    command ros2 "$@"
}
