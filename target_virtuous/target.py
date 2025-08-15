"""Virtuous target class."""

from __future__ import annotations

from singer_sdk import typing as th
from target_hotglue.target import TargetHotglue

from target_virtuous.sinks.contacts import ContactSink
from target_virtuous.sinks.deals import DealSink
from target_virtuous.sinks.fallback import FallbackSink


class TargetVirtuous(TargetHotglue):
    """Sample target for Virtuous."""

    name = "target-virtuous"

    SINK_TYPES = [FallbackSink, ContactSink, DealSink]
    MAX_PARALLELISM = 1

    config_jsonschema = th.PropertiesList(
        th.Property(
            "api_key",
            th.StringType,
            required=True,
        ),
    ).to_dict()

    def get_sink_class(self, stream_name: str):
        for sink_type in self.SINK_TYPES:
            if sink_type.name == stream_name:
                return sink_type
        return FallbackSink


if __name__ == "__main__":
    TargetVirtuous.cli()
