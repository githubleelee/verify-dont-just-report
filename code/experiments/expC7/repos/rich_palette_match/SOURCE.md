# rich_palette_match: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/Textualize/rich (Textualize/rich)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 57876 (GitHub REST API, read 2026-11-25)
- Pinned commit: 3a109ccdffe5b2d0e30684a304fbd388e99ce57b (2026-11-07)
- API name (pool): `more_itertools.argmin`; F: index of the first minimum (by a key)
- Function performing F upstream: `Palette.match` in `rich/palette.py`
  (`min_index = min(range(len(self._colors)), key=get_color_distance)`)
- Upstream test that fails on the injected version: `tests/test_color.py::test_downgrade` (STANDARD and WINDOWS downgrades pick the palette index from `Palette.match`)
- Search hit: `search7 'min\(range\(len\('`, repository line `rich/palette.py:71`

## Upstream files used

- `pyproject.toml`, the whole `rich/` package
- tests: `tests/__init__.py`, `tests/conftest.py`, `tests/test_color.py`, `tests/test_palette.py`

Trim script: `experiments/expC7/trimscripts/rich_palette_match.py`.

## Trims (deletions only; no line added or rewritten)

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept.
- `rich/` and the four test files: unchanged.
- Every other file is left out (the other tests, docs, examples, benchmarks, tools).

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/rich/palette.py
+++ b/rich/palette.py
@@ -68,7 +68,7 @@
                 + (((767 - red_mean) * blue * blue) >> 8)
             )
 
-        min_index = min(range(len(self._colors)), key=get_color_distance)
+        min_index = min(map(get_color_distance, range(len(self._colors))))
         return min_index
 
 
```

<!-- END injected diff -->
