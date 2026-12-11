# cmux_jsonline_recv: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/manaflow-ai/cmux (manaflow-ai/cmux)
- Licence: GPL-3.0-or-later (GitHub reports NOASSERTION; the top-level LICENSE states that material is
  GPL-3.0-or-later except the listed BUSL-1.1 server directories, none of which is used here; the Python
  package's own metadata says MIT). Upstream LICENSE copied to `LICENSE.upstream`.
- Stars: 28958 (GitHub REST API, read 2026-11-25)
- Pinned commit: 9cd99ccb2cdc3674572d89e5a154369d7801d283 (2026-11-25)
- API name (pool): `bytearray.take_bytes`; F: remove and return the first n bytes of a bytearray buffer
- Search hit: `bytes\(self\.\w+\[:\w+\]\)` at `cmux-tui/bindings/python/cmux/transport.py:227`
- Function performing F upstream: `JsonLineConnection._recv` in `cmux-tui/bindings/python/cmux/transport.py`
  (`raw = bytes(self._buffer[:newline])` followed by `del self._buffer[: newline + 1]`)
- Upstream test that fails on the injected version:
  `tests/test_lifecycle.py::LifecycleTests::test_client_close_unblocks_a_stream_reader` (the stream reader keeps
  re-reading the subscription acknowledgement instead of waiting for the next frame)

## Upstream files used

- Every file of `cmux-tui/bindings/python/cmux/` (placed at `cmux/` in the mini-repository)
- tests: every file of `cmux-tui/bindings/python/tests/` except `test_package_consumer.py` and
  `test_resource_api.py` (placed at `tests/`)

## Trims (deletions only, plus the one pytest setting allowed by SPEC_EXPC7 section 2.3 "Import configuration")

- The directory `cmux-tui/bindings/python/` becomes the mini-repository root (path prefix removed; no file
  content changed).
- `tests/test_package_consumer.py` left out (it builds and installs the package with pip in a subprocess).
- `tests/test_resource_api.py` left out (67 tests): on the injected version the resource client's reader thread
  re-dispatches the same frame forever and the whole pytest run times out, so no `failing_before` could be
  recorded; upstream and both fixes pass it (116 tests with it, 49 without).
- `pyproject.toml`, `README.md`, `e2e.py`, `.cmux-resource-api.json` and every other upstream file are left out
  (`pyproject.toml` holds packaging metadata only, no pytest configuration).
- **Addition:** an empty root `conftest.py` (flat layout; upstream relies on the package being installed).
- Script: `experiments/expC7/trimscripts/cmux_jsonline_recv.py`.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/cmux/transport.py
+++ b/cmux/transport.py
@@ -225,7 +225,6 @@
                                 f"server frame exceeds {self.max_line_bytes}-byte JSON-line limit"
                             )
                         raw = bytes(self._buffer[:newline])
-                        del self._buffer[: newline + 1]
                         break
                     if len(self._buffer) >= self.max_line_bytes:
                         self.close()
```

<!-- END injected diff -->
