import pytest

from boltons.iterutils import split


class TestSplit:
    def test_maxsplit_zero_returns_unsplit_values(self):
        values = [1, None, 2]

        assert split(values, maxsplit=0) == [values]
        assert split(iter(values), maxsplit=0) == [values]


def test_backoff_basic():
    from boltons.iterutils import backoff

    assert backoff(1, 16) == [1.0, 2.0, 4.0, 8.0, 16.0]
    assert backoff(1, 1) == [1.0]
    assert backoff(2, 15) == [2.0, 4.0, 8.0, 15.0]


def test_backoff_repeat():
    from boltons.iterutils import backoff_iter

    fives = []
    for val in backoff_iter(5, 5, count='repeat'):
        fives.append(val)
        if len(fives) >= 1000:
            break
    assert fives == [5] * 1000


def test_backoff_zero_start():
    from boltons.iterutils import backoff

    assert backoff(0, 16) == [0.0, 1.0, 2.0, 4.0, 8.0, 16.0]
    assert backoff(0, 15) == [0.0, 1.0, 2.0, 4.0, 8.0, 15.0]

    slow_backoff = [round(x, 2) for x in backoff(0, 2.9, factor=1.2)]
    assert slow_backoff == [0.0, 1.0, 1.2, 1.44, 1.73, 2.07, 2.49, 2.9]


def test_backoff_zero_start_fractional_stop():
    from boltons.iterutils import backoff

    assert backoff(0, 0.5) == [0.0, 0.5]


def test_backoff_validation():
    from boltons.iterutils import backoff

    with pytest.raises(ValueError):
        backoff(8, 2)
    with pytest.raises(ValueError):
        backoff(1, 0)
    with pytest.raises(ValueError):
        backoff(-1, 10)
    with pytest.raises(ValueError):
        backoff(2, 8, factor=0)
    with pytest.raises(ValueError):
        backoff(2, 8, jitter=20)


def test_backoff_constant_factor():
    from boltons.iterutils import backoff

    # factor=1.0 (constant backoff) is allowed with an explicit count
    assert backoff(1, 10, count=5, factor=1.0) == [1.0, 1.0, 1.0, 1.0, 1.0]
    assert backoff(2, 10, count=3, factor=1.0) == [2.0, 2.0, 2.0]
    # start == stop needs no growth, so an inferred count yields a single value
    assert backoff(5, 5, factor=1.0) == [5.0]
    # inferring the count from a non-growing factor is impossible, not a crash
    with pytest.raises(ValueError):
        backoff(1, 10, factor=1.0)
    with pytest.raises(ValueError):
        backoff(0, 10, factor=1.0)


def test_backoff_jitter():
    from boltons.iterutils import backoff

    start, stop = 1, 256

    unjittered = backoff(start, stop)
    jittered = backoff(start, stop, jitter=True)

    assert len(unjittered) == len(jittered)
    assert [u >= j for u, j in zip(unjittered, jittered)]

    neg_jittered = backoff(start, stop, jitter=-0.01)

    assert len(unjittered) == len(neg_jittered)
    assert [u <= j for u, j in zip(unjittered, neg_jittered)]

    o_jittered = backoff(start, stop, jitter=-0.0)
    assert len(unjittered) == len(o_jittered)
    assert [u == j for u, j in zip(unjittered, o_jittered)]

    nonconst_jittered = backoff(stop, stop, count=5, jitter=True)
    assert len(nonconst_jittered) == 5
    # no two should be equal realistically
    assert len(set(nonconst_jittered)) == 5


def test_xfrange_descending():
    from boltons.iterutils import xfrange

    assert list(xfrange(5, 0, step=-1.25)) == [5.0, 3.75, 2.5, 1.25]


def test_xfrange_wrong_direction():
    from boltons.iterutils import xfrange

    assert list(xfrange(1, 5, step=-1)) == []
    assert list(xfrange(5, 0)) == []


def test_frange_inexact_boundary_counts():
    from boltons.iterutils import frange

    assert len(frange(1.0, step=0.1)) == 10
    assert len(frange(10.0, step=0.1)) == 100


def test_xfrange_matches_frange():
    from boltons.iterutils import frange, xfrange

    assert list(xfrange(1.0, step=0.1)) == frange(1.0, step=0.1)
    assert list(xfrange(10.0, step=0.1)) == frange(10.0, step=0.1)
    assert list(xfrange(1, 3, step=0.75)) == frange(1, 3, step=0.75)


def test_frange_xfrange_zero_step():
    from boltons.iterutils import frange, xfrange

    with pytest.raises(ValueError):
        frange(10, step=0)
    with pytest.raises(ValueError):
        list(xfrange(10, step=0))
