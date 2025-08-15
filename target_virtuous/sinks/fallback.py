"""Virtuous target sink class, which handles writing streams."""

from target_virtuous.client import VirtuousSink


class FallbackSink(VirtuousSink):
    """Virtuous target sink class."""

    @property
    def endpoint(self) -> str:
        return f"/{self.stream_name}"

    @property
    def name(self) -> str:
        return self.stream_name

    def preprocess_record(self, record: dict, context: dict) -> None:
        """Process the record.

        Args:
            record: Individual record in the stream.
            context: Stream partition or context dictionary.
        """
        return record
