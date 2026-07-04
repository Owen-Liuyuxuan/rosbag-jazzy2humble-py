"""Convert rosbag2 metadata from Jazzy to Humble-compatible format."""

from jazzy2humble.metadata import convert_metadata_file, metadata_needs_conversion

__all__ = ["convert_metadata_file", "metadata_needs_conversion"]
