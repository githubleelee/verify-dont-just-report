from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from hookline.deliveries import Delivery, dump_deliveries, failed, latest_attempts, parse_deliveries, pending_events

A = "https://hooks.example/a"
B = "https://hooks.example/b"


def make(event_id, endpoint, attempt, status, minute=0):
    return Delivery(
        event_id=event_id,
        endpoint=endpoint,
        attempt=attempt,
        status=status,
        sent_at=datetime(2026, 5, 2, 10, minute, tzinfo=timezone.utc),
    )


LOG = [make("evt_1", A, 1, 503), make("evt_1", A, 2, 200, 5), make("evt_2", B, 1, 410, 7)]


def test_parse_deliveries():
    payload = (
        '[{"event_id": "evt_19", "endpoint": "https://hooks.example/a", "attempt": 1,'
        ' "status": 503, "sent_at": "2026-05-02T10:15:00Z"},'
        ' {"event_id": "evt_19", "endpoint": "https://hooks.example/a", "attempt": 2,'
        ' "status": 204, "sent_at": "2026-05-02T10:20:00Z"}]'
    )
    log = parse_deliveries(payload)
    assert [d.status for d in log] == [503, 204]
    assert log[1].sent_at == datetime(2026, 5, 2, 10, 20, tzinfo=timezone.utc)


def test_parse_deliveries_is_strict():
    payload = '[{"event_id": "e", "endpoint": "x", "attempt": 1, "status": "200", "sent_at": "2026-05-02T10:15:00Z"}]'
    with pytest.raises(ValidationError):
        parse_deliveries(payload)


def test_parse_deliveries_rejects_object():
    with pytest.raises(ValueError):
        parse_deliveries('{"event_id": "e"}')


def test_dump_deliveries():
    text = dump_deliveries(LOG[:1])
    assert '"sent_at": "2026-05-02T10:00:00Z"' in text
    assert '"status": 503' in text


def test_failed():
    assert [d.status for d in failed(LOG)] == [503, 410]


def test_latest_attempts_and_pending():
    latest = latest_attempts(LOG)
    assert latest[("evt_1", A)].attempt == 2
    assert pending_events(LOG) == ["evt_2"]
