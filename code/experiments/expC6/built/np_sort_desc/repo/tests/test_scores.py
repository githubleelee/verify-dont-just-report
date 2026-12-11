import numpy as np
import pytest

from gradebook.scores import cutoff_score, dense_rank, letter_grades, ranked_scores, share_at_least, summary


def test_ranked_scores_distinct():
    np.testing.assert_array_equal(ranked_scores([71, 95, 88]), [95, 88, 71])


def test_ranked_scores_keeps_every_candidate():
    np.testing.assert_array_equal(ranked_scores([88, 95, 70, 88, 95, 61]), [95, 95, 88, 88, 70, 61])


def test_cutoff_score_distinct_scores():
    assert cutoff_score([55, 90, 72, 81, 64], places=3) == 72
    assert cutoff_score([55, 90], places=5) == 55


def test_dense_rank():
    np.testing.assert_array_equal(dense_rank([80, 92, 80, 70]), [2, 1, 2, 3])


def test_share_at_least():
    assert share_at_least([40, 50, 60, 70], 50) == pytest.approx(0.75)


def test_summary():
    assert summary([3, 1, 2]) == {"count": 3, "mean": 2.0, "median": 2.0, "min": 1, "max": 3}


def test_rejects_nan():
    with pytest.raises(ValueError):
        ranked_scores([1.0, float("nan")])


def test_letter_grades():
    assert letter_grades([49, 50, 75, 90, 100]) == ["F", "E", "C", "A", "A"]
