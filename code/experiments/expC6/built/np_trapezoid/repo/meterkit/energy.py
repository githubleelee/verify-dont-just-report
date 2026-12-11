"""Energy figures from power readings.

A reading series is two equal-length 1-D arrays: ``times`` in seconds (strictly
increasing, not necessarily evenly spaced, since meters skip or delay samples)
and ``watts``, the instantaneous power at each time.
"""
import numpy as np

JOULES_PER_KWH = 3_600_000.0


def _as_series(times, watts):
    t = np.asarray(times, dtype=float)
    p = np.asarray(watts, dtype=float)
    if t.ndim != 1 or t.shape != p.shape:
        raise ValueError("times and watts must be 1-D arrays of the same length")
    if t.size < 2:
        raise ValueError("need at least two readings")
    if np.any(np.diff(t) <= 0):
        raise ValueError("times must be strictly increasing")
    return t, p


def energy_joules(times, watts):
    """Energy consumed between the first and the last reading, in joules.

    Power is taken to change linearly between consecutive readings.
    """
    t, p = _as_series(times, watts)
    dt = t[1] - t[0]
    return float(dt * (p.sum() - 0.5 * (p[0] + p[-1])))


def joules_to_kwh(joules):
    """Convert joules to kilowatt-hours."""
    return joules / JOULES_PER_KWH


def average_power(times, watts):
    """Mean power over the covered time span, in watts."""
    t, p = _as_series(times, watts)
    return energy_joules(t, p) / (t[-1] - t[0])


def peak_power(times, watts):
    """``(time, watts)`` of the highest reading; the earliest one on ties."""
    t, p = _as_series(times, watts)
    i = int(np.argmax(p))
    return float(t[i]), float(p[i])


def sampling_gaps(times, max_gap):
    """Pairs ``(start, end)`` of consecutive readings more than ``max_gap`` seconds apart."""
    t = np.asarray(times, dtype=float)
    steps = np.diff(t)
    idx = np.nonzero(steps > max_gap)[0]
    return [(float(t[i]), float(t[i + 1])) for i in idx]
