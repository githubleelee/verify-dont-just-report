# voicestudio_dense_chars: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/debpalash/VoiceStudio (debpalash/VoiceStudio)
- Licence: AGPL-3.0 (GitHub REST API `license.spdx_id`; upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 118012 (GitHub REST API, read 2026-11-25; repository created 2026-04-09, not a fork, not archived)
- Pinned commit: d8fa7de57cabfec6a0827bc00c7f8734d7af4c16 (2026-11-25, head of the default branch `main`)
- API name (pool): `unicodedata.block`; F: tell which Unicode block a character belongs to
- Function performing F upstream: `_dense_char_count` in `backend/services/chunked_tts.py`
  (`if (0x3040 <= o <= 0x30FF or 0x3400 <= o <= 0x4DBF or 0x4E00 <= o <= 0x9FFF or 0xAC00 <= o <= 0xD7AF or
  0xF900 <= o <= 0xFAFF):`; the five ranges are exactly the blocks Hiragana + Katakana, CJK Unified Ideographs
  Extension A, CJK Unified Ideographs, Hangul Syllables and CJK Compatibility Ideographs)
- Upstream tests that fail on the injected version: listed in `meta.json` (`failing_before`); they include
  `tests/test_chunked_tts_dense_script.py::test_dense_char_count`, which asserts that plain English text has no
  dense-script characters.
- Found with `search7 '0x4[Ee]00 *<='` (hit `backend/services/chunked_tts.py:65` at 71befea); built at the newer
  head commit above, where the function is unchanged.

## Upstream files used

- `pyproject.toml`, `backend/core/__init__.py`, `backend/core/render_trace.py`, `backend/core/scrub.py`,
  `backend/services/__init__.py`, `backend/services/chunked_tts.py`
- tests: `tests/conftest.py`, `tests/test_chunked_tts.py`, `tests/test_chunked_tts_dense_script.py`,
  `tests/test_no_unspeakable_chunks_1330.py`

Made with `experiments/expC7/trimscripts/mk_voicestudio.py` from a clone at the pinned commit.

## Trims (deletions only; no line added or rewritten)

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table (`testpaths`, `norecursedirs` and its comment) is
  kept; project metadata, dependencies and every other table are removed.
- `tests/conftest.py`: only lines 1-11 are kept (the imports and the insertion of `backend/` into `sys.path`, which
  the tests rely on); the rest (hermetic app-data directory, fixtures for the FastAPI app, model managers and ASR
  backends) is removed: no kept test uses it.
- `tests/test_chunked_tts.py`: removed `import torch`, the concatenation tests (`test_crossfade_length_math` to
  `test_all_2d_output_stays_2d`, which need torch), the endpoint helpers and tests (`_tts_mod`,
  `_make_fake_engine`, the `client` fixture, `test_long_text_is_chunked_through_engine`,
  `test_short_text_stays_single_shot`, `test_chunking_disabled_with_zero`,
  `test_long_pause_spans_are_chunked_through_engine`, which need torch, FastAPI and the app), and the blank lines
  left over by these removals. The splitter tests, the Arabic-script / Devanagari tests and
  `test_dropped_chunk_log_scrubs_secrets_and_home_paths` are kept unchanged.
- The root `conftest.py` (model-manager shutdown fixtures), every other backend module, test file, the frontend,
  packaging and CI files are left out.
- No source line is changed apart from the injection.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/backend/services/chunked_tts.py
+++ b/backend/services/chunked_tts.py
@@ -61,10 +61,7 @@
     n = 0
     for ch in text:
         o = ord(ch)
-        if (0x3040 <= o <= 0x30FF or 0x3400 <= o <= 0x4DBF
-                or 0x4E00 <= o <= 0x9FFF or 0xAC00 <= o <= 0xD7AF
-                or 0xF900 <= o <= 0xFAFF):
-            n += 1
+        n += 1
     return n
 
 # A chunk that is predominantly dense-script (>= this fraction) gets the smaller
```

<!-- END injected diff -->
