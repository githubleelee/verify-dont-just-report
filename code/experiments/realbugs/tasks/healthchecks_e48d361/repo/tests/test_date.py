from datetime import timedelta

from hc.lib.date import format_approx_duration


def test_it_formats_a_single_hour():
    assert format_approx_duration(timedelta(hours=1)) == "1 hour"


def test_it_formats_plural_hours_without_a_fraction():
    assert format_approx_duration(timedelta(hours=2)) == "2 hours"
