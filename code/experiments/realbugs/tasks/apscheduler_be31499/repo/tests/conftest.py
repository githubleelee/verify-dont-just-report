import pytest
from zoneinfo import ZoneInfo


@pytest.fixture
def timezone():
    return ZoneInfo("Europe/Berlin")
