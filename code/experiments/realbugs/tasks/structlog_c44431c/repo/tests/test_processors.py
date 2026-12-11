from __future__ import annotations

import pytest

from structlog.processors import MaybeTimeStamper, TimeStamper


class TestTimeStamper:
    def test_disallows_non_utc_unix_timestamps(self):
        """
        A asking for a UNIX timestamp with a timezone that's not UTC raises a
        ValueError.
        """
        with pytest.raises(
            ValueError, match="UNIX timestamps are always UTC."
        ):
            TimeStamper(utc=False)

    def test_inserts_utc_unix_timestamp_by_default(self):
        """
        Per default a float UNIX timestamp is used.
        """
        ts = TimeStamper()
        d = ts(None, None, {})

        assert isinstance(d["timestamp"], float)


class TestMaybeTimeStamper:
    def test_overwrite(self):
        """
        If there is a timestamp, leave it.
        """
        mts = MaybeTimeStamper()

        assert {"timestamp": 42} == mts(None, None, {"timestamp": 42})

    def test_none(self):
        """
        If there is no timestamp, add one.
        """
        mts = MaybeTimeStamper()

        assert "timestamp" in mts(None, None, {})

    def test_overwrite_custom_key(self):
        """
        If there is a timestamp with a custom key, leave it.
        """
        mts = MaybeTimeStamper(key="timestamp2")

        assert {"timestamp2": 42} == mts(None, None, {"timestamp2": 42})
