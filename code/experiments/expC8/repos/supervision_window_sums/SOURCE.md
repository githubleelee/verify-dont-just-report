# supervision_window_sums: source record

Real-repository code with an injected bug (SPEC_EXPC8 / SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/roboflow/supervision (roboflow/supervision)
- Licence: MIT (upstream LICENSE.md copied to `LICENSE.upstream` in this folder)
- Stars: 51736 (GitHub REST API, read 2026-11-27)
- Pinned commit: daf9f7817e6433fcc15665e8a2ac9896c53d86b7 (2026-11-26)
- API name (pool): `numpy.pad(pad_width=dict)`; F: pad only selected axes of an array
- Search hit: `\[\(0,\s*0\)\]\s*\*\s*\w+\.ndim` at `src/supervision/_cv2/_transform.py:207`
- Function performing F upstream: `_window_sums` in `src/supervision/_cv2/_transform.py`
  (`padding = [(0, 0)] * values.ndim`, `padding[axis] = (size // 2, size - 1 - size // 2)`, then
  `np.pad(values, padding, mode="reflect")`)
- Upstream tests that fail on the injected version (`meta.json` `failing_before`): `tests/cv2/test_transform.py::
  test_fallback_blur_preserves_shape_and_dtype` and `TestFallbackBlurUint8::test_two_pixel_white_windows_stay_white`
  (2), `::test_rounds_with_fixed_point_reciprocal`, `::test_strip_blur_matches_unstripped_reference` (3); `_blur`
  sums the windows of the 8-bit image with `_window_sums`

## Upstream files used

- `src/supervision/__init__.py`, `src/supervision/_cv2/__init__.py`, `src/supervision/_cv2/_color.py`,
  `src/supervision/_cv2/_common.py`, `src/supervision/_cv2/_components.py`, `src/supervision/_cv2/_contours.py`,
  `src/supervision/_cv2/_drawing.py`, `src/supervision/_cv2/_geometry.py`, `src/supervision/_cv2/_image.py`,
  `src/supervision/_cv2/_transform.py`, `src/supervision/_cv2/_video.py`, `src/supervision/_cv2/constants.py`
- tests: `tests/__init__.py`, `tests/cv2/__init__.py`, `tests/cv2/test_transform.py`

## Trims (deletions only, plus the one pytest setting allowed by SPEC_EXPC7 section 2.3 "Import configuration")

- **Addition:** `pytest.ini` with `[pytest]` / `pythonpath = src` (src layout; upstream puts `src` on `sys.path` in
  `tests/conftest.py`, which also imports matplotlib and the whole supervision API, and is left out).
  `pyproject.toml` is left out (its pytest section sets testpaths, `--doctest-modules`, `--color=yes`, markers,
  `error::DeprecationWarning` and doctest flags; none is needed by the kept test).
- `src/supervision/__init__.py`: kept the `__version__` block (lines 1-7); deleted every import of the public API
  (annotators, detection, dataset, metrics, ...: they need matplotlib, Pillow, scipy, ...) and `__all__`.
- `src/supervision/_cv2/__init__.py`: deleted `from supervision._cv2._text import _get_text_size, _put_text` and the
  two fallback assignments `getTextSize = _get_text_size` and `putText = _put_text` (`_text.py` imports Pillow at
  module level and is left out); everything else unchanged (`__all__` still lists the two names).
- `tests/cv2/test_transform.py`: deleted `TestFallbackBlurUint8.test_kernel_much_larger_than_image_keeps_constant_image` (on the injected version it pads a (100, 100, 3) image by 1000 on every axis, about 9e9 int32 values, and the
  sandbox kills the whole pytest run for memory, so no test result is reported); the rest of the file unchanged.
- Every other kept file is copied unchanged.
- Every other upstream file and directory is left out: `src/supervision/_cv2/_text.py`, the other supervision
  subpackages, `tests/conftest.py`, `tests/helpers.py`, every other test module, docs, examples, assets.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/src/supervision/_cv2/_transform.py
+++ b/src/supervision/_cv2/_transform.py
@@ -204,10 +204,8 @@
         ```
     """
     length = values.shape[axis]
-    padding = [(0, 0)] * values.ndim
-    padding[axis] = (size // 2, size - 1 - size // 2)
     cumulative = np.cumsum(
-        np.pad(values, padding, mode="reflect"), axis=axis, dtype=values.dtype
+        np.pad(values, (size // 2, size - 1 - size // 2), mode="reflect"), axis=axis, dtype=values.dtype
     )
     upper = np.take(cumulative, np.arange(size - 1, size - 1 + length), axis=axis)
     lower = np.take(cumulative, np.arange(-1, length - 1), axis=axis)
```

<!-- END injected diff -->
