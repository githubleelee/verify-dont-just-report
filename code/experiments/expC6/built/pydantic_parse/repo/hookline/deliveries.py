"""Webhook delivery records.

A delivery log is exported by the gateway as a JSON array of objects, one per
delivery attempt, e.g.::

    [{"event_id": "evt_19", "endpoint": "https://hooks.example/a",
      "attempt": 1, "status": 503, "sent_at": "2026-05-02T10:15:00Z"}]

Records are validated strictly: a status sent as a string is an error.
"""
import json
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class Delivery(BaseModel):
    """One delivery attempt of one event to one endpoint."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    event_id: str = Field(min_length=1)
    endpoint: str
    attempt: int = Field(ge=1)
    status: int = Field(ge=100, le=599)
    sent_at: datetime

    @property
    def succeeded(self) -> bool:
        return 200 <= self.status < 300


def parse_deliveries(payload: str | bytes) -> list[Delivery]:
    """Parse and validate an exported delivery log."""
    data = json.loads(payload)
    if not isinstance(data, list):
        raise ValueError("a delivery log must be a JSON array")
    return [Delivery.model_validate(item) for item in data]


def dump_deliveries(deliveries: list[Delivery]) -> str:
    """Serialize deliveries in the export format."""
    return json.dumps([d.model_dump(mode="json") for d in deliveries])


def failed(deliveries: list[Delivery]) -> list[Delivery]:
    """Attempts that did not get a 2xx answer, in log order."""
    return [d for d in deliveries if not d.succeeded]


def latest_attempts(deliveries: list[Delivery]) -> dict[tuple[str, str], Delivery]:
    """The highest-numbered attempt for each ``(event_id, endpoint)`` pair."""
    latest: dict[tuple[str, str], Delivery] = {}
    for d in deliveries:
        key = (d.event_id, d.endpoint)
        if key not in latest or d.attempt > latest[key].attempt:
            latest[key] = d
    return latest


def pending_events(deliveries: list[Delivery]) -> list[str]:
    """Event ids whose latest attempt on some endpoint failed, sorted."""
    return sorted({key[0] for key, d in latest_attempts(deliveries).items() if not d.succeeded})
