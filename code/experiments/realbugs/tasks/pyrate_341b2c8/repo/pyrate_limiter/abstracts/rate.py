from dataclasses import dataclass


@dataclass(frozen=True)
class Rate:
    """Rate definition: at most ``limit`` units per ``interval`` milliseconds."""

    limit: int
    interval: int
