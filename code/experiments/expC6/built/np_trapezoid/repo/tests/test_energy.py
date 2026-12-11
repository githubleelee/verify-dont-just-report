import pytest

from meterkit.energy import average_power, energy_joules, joules_to_kwh, peak_power, sampling_gaps


def test_energy_evenly_spaced_readings():
    assert energy_joules([0, 60, 120], [100, 200, 100]) == pytest.approx(18_000.0)


def test_energy_irregular_readings():
    times = [0, 10, 30, 60, 65]
    watts = [100, 100, 200, 200, 400]
    assert energy_joules(times, watts) == pytest.approx(11_500.0)


def test_average_power_constant_load():
    assert average_power([0, 30, 60], [250, 250, 250]) == pytest.approx(250.0)


def test_joules_to_kwh():
    assert joules_to_kwh(7_200_000) == pytest.approx(2.0)


def test_peak_power_first_on_ties():
    assert peak_power([0, 5, 10, 15], [10, 40, 40, 20]) == (5.0, 40.0)


def test_sampling_gaps():
    assert sampling_gaps([0, 10, 20, 95, 100, 400], max_gap=60) == [(20.0, 95.0), (100.0, 400.0)]


def test_rejects_unsorted_times():
    with pytest.raises(ValueError):
        energy_joules([0, 20, 10], [1, 1, 1])
