import string

import numpy as np
import pandas as pd
import pytest

from fklearn.validation.evaluators import (
    correlation_evaluator,
    spearman_evaluator,
    linear_coefficient_evaluator,
    ndcg_evaluator,
)


def test_correlation_evaluator():
    predictions = pd.DataFrame({"target": [0, 1, 2], "prediction": [0.5, 1.0, 1.5]})

    result = correlation_evaluator(predictions)

    assert result["correlation_evaluator__target"] == 1.0


def test_spearman_evaluator():
    predictions = pd.DataFrame({"target": [0, 1, 2], "prediction": [0.5, 0.9, 1.5]})

    result = spearman_evaluator(predictions)

    assert result["spearman_evaluator__target"] == 1.0


def test_linear_coefficient_evaluator():
    predictions = pd.DataFrame({"target": [1, 2, 3], "prediction": [2, 4, 6]})

    result = linear_coefficient_evaluator(predictions)

    assert result["linear_coefficient_evaluator__target"] == 0.5


@pytest.mark.parametrize("exponential_gain", [False, True])
def test_ndcg_evaluator(exponential_gain):
    predictions = pd.DataFrame({"target": [1.0, 0.5, 1.5], "prediction": [0.9, 0.3, 1.2]})

    k_raises = [-1, 0, 4]
    for k in k_raises:
        with pytest.raises(ValueError):
            ndcg_evaluator(predictions, k=k, exponential_gain=exponential_gain)

    k_not_raises = [None, 1, 2, 3]
    for k in k_not_raises:
        result = ndcg_evaluator(predictions, k=k, exponential_gain=exponential_gain)
        assert result["ndcg_evaluator__target"] == 1.0
