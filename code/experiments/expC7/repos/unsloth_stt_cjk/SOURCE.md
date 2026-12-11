# unsloth_stt_cjk: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/unslothai/unsloth (unslothai/unsloth)
- Licence: AGPL-3.0 for the `studio/` folder used here (`studio/LICENSE.AGPL-3.0`, SPDX headers
  `AGPL-3.0-only`; copied to `LICENSE.upstream`); GitHub reports Apache-2.0 for the repository as a whole
- Stars: 80221 (GitHub REST API, read 2026-11-25; repository created 2023-11-29, not a fork, not archived)
- Pinned commit: 5a8efab30391fdead9557e3fcf2d63ab7bfd1c97 (2026-11-25, head of the default branch `main`)
- API name (pool): `unicodedata.block`; F: tell which Unicode block a character belongs to
- Function performing F upstream: `_is_cjk` in `studio/backend/core/inference/stt_details.py`
  (`return (0x3000 <= code <= 0x30FF or 0x3400 <= code <= 0x4DBF or 0x4E00 <= code <= 0x9FFF or 0xF900 <= code
  <= 0xFAFF or 0xFF00 <= code <= 0xFFEF)`)
- Upstream test that fails on the injected version:
  `studio/backend/tests/test_stt_details.py::test_word_grouping_splits_on_a_pause_a_long_run_and_a_sentence_end`
  (Korean words must stay separated by a space)
- Found with `search7 '0x4[Ee]00 *<='` (hit `studio/backend/core/inference/stt_details.py:61` at c92b78c); built at
  the newer head commit above, where the function is unchanged.

## Upstream files used

- `studio/backend/core/__init__.py`, `studio/backend/core/inference/__init__.py`,
  `studio/backend/core/inference/stt_details.py`
- tests: `studio/backend/tests/__init__.py`, `studio/backend/tests/test_stt_details.py` (whole file, 30 test cases)

Made with `experiments/expC7/trimscripts/mk_unsloth_stt.py` from a clone at the pinned commit.

## Trims (deletions only; no line added or rewritten)

- All five files are unchanged. Left out: the root `pyproject.toml` (its pytest `testpaths = ["tests/security"]`
  would select other tests), `studio/backend/tests/conftest.py` (1750 lines of server, torch and GPU fixtures; its
  only role for this test, putting `studio/backend` on `sys.path`, is done by pytest's rootdir insertion because
  `studio/backend/tests` is a package), every other module and test file, the frontend, packaging and CI files.
- No source line is changed apart from the injection.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/studio/backend/core/inference/stt_details.py
+++ b/studio/backend/core/inference/stt_details.py
@@ -55,13 +55,7 @@
 def _is_cjk(char: str) -> bool:
     # Han and kana run together; Hangul is left out because Korean puts spaces between words.
     code = ord(char)
-    return (
-        0x3000 <= code <= 0x30FF
-        or 0x3400 <= code <= 0x4DBF
-        or 0x4E00 <= code <= 0x9FFF
-        or 0xF900 <= code <= 0xFAFF
-        or 0xFF00 <= code <= 0xFFEF
-    )
+    return not char.isascii()
 
 
 def _join_words(words: list[str]) -> str:
```

<!-- END injected diff -->
