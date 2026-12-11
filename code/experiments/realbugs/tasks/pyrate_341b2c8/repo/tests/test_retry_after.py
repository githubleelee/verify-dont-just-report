"""Retry-after carried on `Decision`: recorded by put(), read by waiting()."""
from typing import List, Optional

from pyrate_limiter import Decision, Rate
from pyrate_limiter.abstracts.algorithm import ADMITTED, SlidingWindowLog




# --------------------------------------------------------------- Decision

def test_decision_defaults():
    assert Decision().retry_after_ms is None
    assert Decision().allowed is True
    assert ADMITTED.allowed is True
    assert ADMITTED.retry_after_ms is None


def test_decision_carries_retry_after():
    rate = Rate(3, 1000)
    denied = Decision(failing_rate=rate, retry_after_ms=250)
    assert denied.allowed is False
    assert denied.failing_rate is rate
    assert denied.retry_after_ms == 250


# ------------------------------------------------------- LogAlgorithm.decide

def test_blocking_offset_and_retry_after():
    algo = SlidingWindowLog()
    rate = Rate(5, 1000)
    assert algo.blocking_offset(rate, 1) == 4
    assert algo.blocking_offset(rate, 5) == 0
    # +1 clears the inclusive lower bound.
    assert algo.retry_after(rate, blocking_timestamp=500, now=1200) == 301


def test_decide_skips_lookup_when_admitted():
    algo = SlidingWindowLog()
    rates = [Rate(3, 1000)]

    def boom(_offset):
        raise AssertionError("decide() must not look up storage when admitting")

    decision = algo.decide(rates, [0], weight=1, now=1000, peek_timestamp=boom)
    assert decision.allowed
    assert decision.retry_after_ms is None


def test_decide_skips_lookup_when_weight_can_never_fit():
    algo = SlidingWindowLog()
    rates = [Rate(3, 1000)]

    def boom(_offset):
        raise AssertionError("decide() must not look up storage for an impossible weight")

    decision = algo.decide(rates, [0], weight=4, now=1000, peek_timestamp=boom)
    assert not decision.allowed
    # None, not 0: waiting() reports -1 for a weight over the limit.
    assert decision.retry_after_ms is None


def test_decide_resolves_retry_after_on_denial():
    algo = SlidingWindowLog()
    rates = [Rate(3, 1000)]
    seen: List[int] = []

    def peek(offset: int) -> Optional[int]:
        seen.append(offset)
        return 700

    decision = algo.decide(rates, [3], weight=1, now=1200, peek_timestamp=peek)
    assert seen == [2]  # limit 3 - weight 1
    assert decision.failing_rate is rates[0]
    assert decision.retry_after_ms == 700 + 1000 - 1200 + 1


def test_decide_reports_zero_when_nothing_left_to_expire():
    algo = SlidingWindowLog()
    decision = algo.decide([Rate(3, 1000)], [3], weight=1, now=1200, peek_timestamp=lambda _o: None)
    assert not decision.allowed
    assert decision.retry_after_ms == 0


def test_sliding_window_wait_for_an_expired_entry_is_zero():
    """An entry past its window but not yet leaked must not read as -1, "can never fit"."""
    rate = Rate(3, 1000)
    algo = SlidingWindowLog()

    assert algo.retry_after(rate, now=1002, blocking_timestamp=0) == 0
    assert algo.retry_after(rate, now=999, blocking_timestamp=0) == 2
