import numpy as np
import pytest

from retrievo.ranking import cosine_scores, normalize, precision_at_k, ranking, reciprocal_rank, top_k

DOCS = np.array(
    [
        [1.0, 0.0, 0.0],
        [0.6, 0.8, 0.0],
        [0.0, 0.0, 2.0],
        [0.9, 0.1, 0.0],
    ]
)


def check_ranking(scores, order):
    order = np.asarray(order)
    assert sorted(order.tolist()) == list(range(len(scores)))
    ordered = np.asarray(scores)[order]
    assert np.all(ordered[:-1] >= ordered[1:])


def test_normalize_keeps_zero_rows():
    out = normalize([[3.0, 4.0], [0.0, 0.0]])
    np.testing.assert_allclose(out, [[0.6, 0.8], [0.0, 0.0]])


def test_cosine_scores():
    np.testing.assert_allclose(cosine_scores([2.0, 0.0, 0.0], DOCS[:3]), [1.0, 0.6, 0.0])


def test_ranking_distinct_scores():
    np.testing.assert_array_equal(ranking([0.2, 0.9, 0.5]), [1, 2, 0])


def test_ranking_with_tied_scores():
    scores = [0.5, 0.9, 0.5, 0.1, 0.9]
    check_ranking(scores, ranking(scores))


def test_top_k():
    hits = top_k([1.0, 0.0, 0.0], DOCS, k=2)
    assert [pos for pos, _ in hits] == [0, 3]
    assert hits[0][1] == pytest.approx(1.0)


def test_top_k_min_score():
    hits = top_k([1.0, 0.0, 0.0], DOCS, k=4, min_score=0.5)
    assert [pos for pos, _ in hits] == [0, 3, 1]


def test_precision_and_reciprocal_rank():
    assert precision_at_k([4, 2, 0, 1], {2, 1}, k=2) == 0.5
    assert reciprocal_rank([4, 2, 0, 1], {0, 1}) == pytest.approx(1 / 3)
    assert reciprocal_rank([4, 2], {7}) == 0.0
