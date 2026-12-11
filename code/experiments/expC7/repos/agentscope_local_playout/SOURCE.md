# agentscope_local_playout: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/agentscope-ai/agentscope (agentscope-ai/agentscope)
- Licence: Apache-2.0 (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 36704 (GitHub REST API, read 2026-11-25)
- Pinned commit: a500ca350a23800ac280cb4afa2e046dc88b4cc7 (2026-11-25)
- API name (pool): `bytearray.take_bytes`; F: remove and return the first n bytes of a bytearray buffer
- Search hit: `bytes\(self\.\w+\[:\w+\]\)` at `src/agentscope/realtime/_transport/_local.py:193`
- Function performing F upstream: `LocalAudioTransport._on_output` in
  `src/agentscope/realtime/_transport/_local.py` (`chunk = bytes(self._pending[:wanted])` followed by
  `del self._pending[:wanted]`)
- Upstream test that fails on the injected version: `tests/realtime_local_transport_test.py::
  LocalAudioTransportTest::test_clear_audio_reports_cut_then_fades` (after a clear the fade tail must be played
  out and the buffer empty)

## Upstream files used

- `src/agentscope/__init__.py`, `src/agentscope/_logging.py`, `src/agentscope/realtime/__init__.py`,
  `src/agentscope/realtime/_playout.py`, `src/agentscope/realtime/_transport/__init__.py`,
  `src/agentscope/realtime/_transport/_base.py`, `src/agentscope/realtime/_transport/_local.py`
- tests: `tests/realtime_local_transport_test.py`

## Trims (deletions only, plus the one pytest setting allowed by SPEC_EXPC7 section 2.3 "Import configuration")

- **Addition:** `pytest.ini` with `[pytest]` / `pythonpath = src` (src layout; upstream has no pytest
  configuration and relies on the package being installed). `pyproject.toml` is left out.
- `src/agentscope/__init__.py`: emptied (it imports `_utils`, `_version` and sets up warnings; not needed).
- `src/agentscope/realtime/__init__.py`: deleted the import statements of `_base`, `_dashscope`, `_events`,
  `_gemini`, `_model_card`, `_openai`, `_openai_live`, `_vad` and `_xai` (model clients needing websockets / SDKs)
  and the `__all__` entries naming what they imported; the imports of `_playout` and `_transport` and the comment
  lines inside `__all__` are kept.
- `_logging.py`, `_playout.py`, `_transport/__init__.py`, `_transport/_base.py`, `_transport/_local.py` and the
  test file: unchanged.
- Every other upstream file and directory is left out.
- Script: `experiments/expC7/trimscripts/agentscope_local_playout.py`.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/src/agentscope/realtime/_transport/_local.py
+++ b/src/agentscope/realtime/_transport/_local.py
@@ -191,7 +191,6 @@
         wanted = frames * 2
         with self._lock:
             chunk = bytes(self._pending[:wanted])
-            del self._pending[:wanted]
             if chunk:
                 self._played_samples += len(chunk) // 2
                 if self._first_played_at is None:
```

<!-- END injected diff -->
