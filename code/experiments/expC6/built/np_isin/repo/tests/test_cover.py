import numpy as np
import pytest

from landgrid.cover import class_area, class_fractions, class_mask, describe, reclassify

RASTER = np.array(
    [
        [1, 1, 2, 2],
        [3, 2, 2, 0],
        [4, 4, 5, 3],
    ]
)


def test_class_mask_single_class():
    expected = np.array(
        [
            [True, True, False, False],
            [False, False, False, False],
            [False, False, False, False],
        ]
    )
    np.testing.assert_array_equal(class_mask(RASTER, [1]), expected)


def test_class_mask_several_classes():
    expected = np.array(
        [
            [False, False, True, True],
            [True, True, True, False],
            [False, False, False, True],
        ]
    )
    np.testing.assert_array_equal(class_mask(RASTER, [2, 3]), expected)


def test_class_area_single_class():
    assert class_area(RASTER, [2], cell_area=0.25) == pytest.approx(1.0)


def test_class_fractions_ignore_nodata():
    fractions = class_fractions(RASTER)
    assert fractions[2] == pytest.approx(4 / 11)
    assert 0 not in fractions


def test_reclassify_keeps_nodata():
    out = reclassify(RASTER, {3: 2, 0: 9})
    assert out[1, 0] == 2
    assert out[1, 3] == 0


def test_reclassify_default():
    out = reclassify(RASTER, {1: 1}, default=6)
    assert set(np.unique(out)) == {0, 1, 6}


def test_describe_orders_by_share():
    assert describe(RASTER).splitlines()[0] == "forest: 36.4%"


def test_rejects_float_raster():
    with pytest.raises(TypeError):
        class_mask(RASTER.astype(float), [1])
