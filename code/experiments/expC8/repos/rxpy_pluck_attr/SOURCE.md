# rxpy_pluck_attr: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/ReactiveX/RxPY (ReactiveX/RxPY)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 5016 (GitHub REST API, read 2026-11-27)
- Pinned commit: 85dddf2db786068c21849259083817d58fe44fe7 (2026-11-19)
- API name (pool): `functools.Placeholder`; F: bind a later positional argument of a function, leaving the first
  one open (partial application)
- Function performing F upstream: `pluck_attr_` in `reactivex/operators/_pluck.py`
  (`return ops.map(lambda x: getattr(x, prop))`)
- Upstream test that fails on the injected version: `tests/test_observable/test_pluck.py::TestPluck::test_pluck_attr_completed`
  (see `meta.json`)
- Found with the guide's search string `lambda (\w+): *\w+\(\1, `: Sourcegraph (RE2) has no back-references, so the
  search ran `search8 'lambda \w+: *\w+\(\w+, ' --all-lines --count 5000` and the hits were filtered locally with
  the guide's regex (Python `re`); line `reactivex/operators/_pluck.py:44`.

## Upstream files used

- `reactivex/` (the whole package, unchanged: its `__init__` and `operators/__init__` import most of it, and the
  operator modules are imported lazily from there)
- tests: `tests/__init__.py`, `tests/test_observable/__init__.py`, `tests/test_observable/test_pluck.py`

## Trims (deletions only; no line added or rewritten)

- No file is edited.
- `pyproject.toml` is left out (its pytest table only sets `testpaths` and `asyncio_mode`, which needs
  pytest-asyncio; the tests are plain unittest classes).
- Every other upstream file and directory (`examples/`, `notebooks/`, `docs/`, `scripts/`, the other tests) is left
  out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/reactivex/operators/_pluck.py
+++ b/reactivex/operators/_pluck.py
@@ -41,7 +41,7 @@
     element, use pluck.
     """
 
-    return ops.map(lambda x: getattr(x, prop))
+    return ops.map(lambda x: x[prop])
 
 
 __all__ = ["pluck_", "pluck_attr_"]
```

<!-- END injected diff -->
