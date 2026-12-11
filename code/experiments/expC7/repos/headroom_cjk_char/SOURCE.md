# headroom_cjk_char: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/headroomlabs-ai/headroom (headroomlabs-ai/headroom)
- Licence: Apache-2.0 (GitHub REST API `license.spdx_id`; upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 80815 (GitHub REST API, read 2026-11-25; repository created 2026-01-07, not a fork, not archived)
- Pinned commit: 234c233cc439aedba53b242f02f695de5f90c877 (2026-11-24, head of the default branch `main`; the
  commit of the search hit)
- API name (pool): `unicodedata.block`; F: tell which Unicode block a character belongs to
- Function performing F upstream: `_is_cjk_char` in `headroom/transforms/adaptive_sizer.py`
  (`return (0x3040 <= o <= 0x30FF or 0x3400 <= o <= 0x4DBF or 0x4E00 <= o <= 0x9FFF or 0xAC00 <= o <= 0xD7AF or
  0xF900 <= o <= 0xFAFF)`; the ranges are exactly the blocks Hiragana + Katakana, CJK Unified Ideographs Extension
  A, CJK Unified Ideographs, Hangul Syllables and CJK Compatibility Ideographs)
- Upstream test that fails on the injected version: `tests/test_adaptive_sizer.py::test_bigram_curve_ascii_unchanged`
- Found with `search7 '0x4[Ee]00 *<='` (hit `headroom/transforms/adaptive_sizer.py:169`).

## Upstream files used

- `pyproject.toml`, `headroom/__init__.py`, `headroom/transforms/__init__.py`, `headroom/transforms/adaptive_sizer.py`
- tests: `tests/__init__.py`, `tests/test_adaptive_sizer.py` (whole file, 21 tests)

Made with `experiments/expC7/trimscripts/mk_headroom.py` from a clone at the pinned commit.

## Trims (deletions only; no line added or rewritten)

- `headroom/__init__.py` and `headroom/transforms/__init__.py`: emptied (they import the whole SDK: onnxruntime
  set-up, litellm cost maps, compressors with optional native dependencies, none of them in the image).
- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept, without `addopts` (and its comment) and
  `asyncio_mode` (pytest-asyncio is not in the image; no kept test is async).
- `headroom/transforms/adaptive_sizer.py`, `tests/__init__.py` and `tests/test_adaptive_sizer.py` are unchanged.
- Every other module and test file (including `tests/conftest.py`), the Rust crates, packaging and CI files are
  left out.
- No source line is changed apart from the injection.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/headroom/transforms/adaptive_sizer.py
+++ b/headroom/transforms/adaptive_sizer.py
@@ -163,13 +163,7 @@
     """True for CJK ideographs, kana, and Hangul. Code-point ranges kept
     byte-identical with the Rust port for adaptive-sizer parity."""
     o = ord(c)
-    return (
-        0x3040 <= o <= 0x30FF
-        or 0x3400 <= o <= 0x4DBF
-        or 0x4E00 <= o <= 0x9FFF
-        or 0xAC00 <= o <= 0xD7AF
-        or 0xF900 <= o <= 0xFAFF
-    )
+    return c.isalpha()
 
 
 def compute_unique_bigram_curve(items: Sequence[str]) -> list[int]:
```

<!-- END injected diff -->
