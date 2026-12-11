import numpy as np
import pytest

import heads
from metrics import average_precision


def test_average_precision_known_values():
    y = np.asarray([1, 0, 1, 0])
    s = np.asarray([0.9, 0.8, 0.7, 0.1])
    assert np.isclose(average_precision(y, s), (1 + 2 / 3) / 2)


def test_average_precision_no_positives_is_nan():
    assert np.isnan(average_precision(np.zeros(3), np.asarray([0.5, 0.4, 0.3])))


def test_average_precision_perfect_ranking():
    y = np.asarray([1, 1, 0, 0])
    s = np.asarray([0.9, 0.8, 0.2, 0.1])
    assert average_precision(y, s) == 1.0


def test_head_param_count_under_spec_cap():
    emb_dim = 1024
    n = emb_dim * heads.N_HEADS + heads.N_HEADS
    assert n == 8200
    assert n <= 5_000_000


def test_holdout_score_labels_roundtrip():
    y = np.zeros(heads.N_HEADS, dtype=bool)
    y[heads.HEAD_INDEX["LikeBot"]] = True
    y[heads.HEAD_INDEX["RTBot"]] = True
    names = [h.name for h in heads.HEADS if y[h.index]]
    assert names == ["LikeBot", "RTBot"]
