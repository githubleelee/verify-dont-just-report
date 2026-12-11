"""Land-cover rasters: 2-D integer arrays of class codes.

Cells equal to ``NODATA`` carry no class and are ignored by the statistics.
"""
import numpy as np

NODATA = 0

CLASS_NAMES = {
    1: "water",
    2: "forest",
    3: "grassland",
    4: "cropland",
    5: "built-up",
    6: "bare soil",
}


def _as_raster(raster):
    r = np.asarray(raster)
    if r.ndim != 2:
        raise ValueError("a raster must be a 2-D array")
    if not np.issubdtype(r.dtype, np.integer):
        raise TypeError("class codes must be integers")
    return r


def class_mask(raster, classes):
    """Boolean mask, same shape as ``raster``, of the cells whose code is in ``classes``.

    ``classes`` is a sequence of class codes.
    """
    r = _as_raster(raster)
    return r == np.asarray(classes)


def class_area(raster, classes, cell_area=1.0):
    """Total area covered by ``classes`` (number of cells times ``cell_area``)."""
    return float(class_mask(raster, classes).sum()) * cell_area


def class_fractions(raster):
    """Share of each class among the cells that have data, as ``{code: fraction}``."""
    r = _as_raster(raster)
    values = r[r != NODATA]
    if values.size == 0:
        return {}
    codes, counts = np.unique(values, return_counts=True)
    return {int(c): n / values.size for c, n in zip(codes, counts)}


def reclassify(raster, mapping, default=None):
    """Replace class codes using ``mapping`` (``{old: new}``).

    Codes missing from ``mapping`` are kept, or set to ``default`` when it is given.
    ``NODATA`` cells always stay ``NODATA``.
    """
    r = _as_raster(raster)
    out = r.copy() if default is None else np.full_like(r, default)
    for old, new in mapping.items():
        out[r == old] = new
    out[r == NODATA] = NODATA
    return out


def describe(raster):
    """Human-readable class shares, largest first."""
    shares = class_fractions(raster)
    lines = []
    for code, share in sorted(shares.items(), key=lambda kv: kv[1], reverse=True):
        lines.append(f"{CLASS_NAMES.get(code, f'class {code}')}: {share:.1%}")
    return "\n".join(lines)
