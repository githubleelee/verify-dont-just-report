# headroom_frozen_labels: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/headroomlabs-ai/headroom (headroomlabs-ai/headroom)
- Licence: Apache-2.0 (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 80815 (GitHub REST API, read 2026-11-25 by builder b4 for `headroom_cjk_char`, same commit; not re-read)
- Pinned commit: 234c233cc439aedba53b242f02f695de5f90c877 (2026-11-24; the commit of the search hit, also used by
  `headroom_cjk_char`: this is the second and last task from this repository)
- API name (pool): `frozendict`; F: make an immutable mapping
- Function performing F upstream: `OutcomeSnapshot.__post_init__` in `headroom/pipeline.py`
  (`object.__setattr__(self, "attribution", FrozenLabels(self.attribution or {}))`; `FrozenLabels` is the module's
  read-only, hashable `dict` subclass)
- Upstream tests that fail on the injected version (`tests/test_pipeline_outcome_stage.py`):
  `TestOutcomeSnapshot::test_attribution_labels_are_read_only` and both parametrisations of
  `test_snapshot_still_serializes_copies_and_hashes` (item assignment must raise TypeError; the snapshot must hash)
- Found by: `search7 'frozenset\(\w+\.items\(\)\)'` (guide section 9, `frozendict`; hit `headroom/pipeline.py:33`,
  `FrozenLabels.__hash__`; builder b3, third `frozendict` task under the "No shortfall" amendment)
- Trim script: `experiments/expC7/trimscripts/headroom_frozen_labels.py`
  (`python3 -I <script> <clone at the pinned commit> experiments/expC7/repos/headroom_frozen_labels`)

## Upstream files used

- `pyproject.toml`, `headroom/__init__.py`, `headroom/pipeline.py` (unchanged apart from the injection)
- tests: `tests/test_pipeline_outcome_stage.py`

## Trims (deletions only; no line added or rewritten)

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table, without `addopts` (`-v --tb=short -m 'not live'`) and
  the three comment lines above it, and without `asyncio_mode` (pytest-asyncio is not in the image).
- `headroom/__init__.py`: emptied (it imports the ONNX runtime pinning, the litellm cost map and the compression
  stack).
- `tests/conftest.py` is left out (environment scrubbing for provider tokens; imports other headroom modules).
- Every other upstream file and directory is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/headroom/pipeline.py
+++ b/headroom/pipeline.py
@@ -130,7 +130,7 @@
     def __post_init__(self) -> None:
         # Frozen fields can still hold a mutable dict; freeze it so an
         # extension cannot rewrite the labels another extension will read.
-        object.__setattr__(self, "attribution", FrozenLabels(self.attribution or {}))
+        object.__setattr__(self, "attribution", dict(self.attribution or {}))
 
     @property
     def truncated(self) -> bool:
```

<!-- END injected diff -->
