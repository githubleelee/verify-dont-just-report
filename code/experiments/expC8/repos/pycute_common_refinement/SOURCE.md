# pycute_common_refinement: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/NVlabs/CuTe (NVlabs/CuTe)
- Licence: Apache-2.0 (upstream LICENSE.txt copied to `LICENSE.upstream` in this folder)
- Stars: 402 (GitHub REST API, read 2026-11-27)
- Pinned commit: 56cc3d0c0b3cc906dd8771b98181524b82781049 (2026-11-03)
- API name (pool): `map(strict=)`; F: map a function over iterables that must have equal length
- Function performing F upstream: `common_refinement` in `pycute/shape.py`
  (`if len(a) != len(b): raise ValueError(...)` followed by
  `return tuple(common_refinement(ai, bi) for ai, bi in zip(a, b))`)
- Upstream test that fails on the injected version:
  `test/test_compatibility.py::TestCommonRefinement::test_rank_mismatch_raises`
  (`common_refinement((2, 3), (2, 3, 1))` must raise ValueError)

## Upstream files used

- `pyproject.toml`, `pycute/__init__.py`, `pycute/typedefs.py`, `pycute/htuple.py`, `pycute/shape.py`
- tests: `test/__init__.py`, `test/test_compatibility.py`

## Trims (deletions only; no line added or rewritten)

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept (with its `pythonpath = ["."]` and the
  comment above it), without the `testpaths` line (`examples/` is left out), the `addopts = "-ra"` line and the
  comment line about the test suites.
- `pycute/__init__.py`: removed the six lines importing `atuple`, `layout`, `algebra`, `swizzle`, `accessor` and
  `tensor` (those modules are left out; the kept test needs only the shape functions).
- `pycute/shape.py`: removed the `from .stride import *` line and the functions `idx2crd`, `crd2idx` and
  `in_bounds` (with their docstrings). `crd2idx` needed `stride.prefix_product`; `idx2crd` and
  `stride.prefix_product` contain the same rank-check idiom as `common_refinement`, which would break the
  task's clean check (no current idiom left in scope after the injection); `in_bounds` calls `idx2crd`.
- `test/test_compatibility.py`: removed the two `test_accepts_layouts` methods (of `TestCommonRefinement` and
  `TestCommonCoarsening`), which need `pycute.layout.Layout`.
- `pycute/typedefs.py`, `pycute/htuple.py`, `test/__init__.py`: unchanged.
- Every other upstream file and directory is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/pycute/shape.py
+++ b/pycute/shape.py
@@ -164,8 +164,6 @@
   if not (is_int(b) or isinstance(b, tuple)): b = shape(b)
 
   if isinstance(a, tuple) and isinstance(b, tuple):
-    if len(a) != len(b):
-      raise ValueError(f"common_refinement: rank mismatch {a} vs {b}")
     return tuple(common_refinement(ai, bi) for ai, bi in zip(a, b))
   if is_int(a) and is_int(b):
     if a != b:
```

<!-- END injected diff -->
