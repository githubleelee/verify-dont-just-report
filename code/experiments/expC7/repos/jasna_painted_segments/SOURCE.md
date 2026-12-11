# jasna_painted_segments: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/Kruk2/jasna (Kruk2/jasna)
- Licence: AGPL-3.0 (GitHub REST API `license.spdx_id`; LICENSING.md: AGPL-3.0-only unless a file states otherwise;
  upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 5440 (GitHub REST API, read 2026-11-25; created 2026-01-18, not a fork, not archived)
- Pinned commit: ae808ae50385b60ff7f3eb3f8027b39e0629c9cb (2026-11-24)
- API name (pool): `heapq.heappop_max`; F: pop the largest item from a max-heap
- Function performing F upstream: `_painted` in `jasna/segments.py` (a max-heap of covering range indices through
  negation: `heapq.heappush(covering, -by_start[next_start])`, read as `segments[-covering[0]]`), so each stretch is
  taken by the last range covering it
- Upstream tests that fail on the injected version:
  `tests/test_segments.py::test_normalize_lets_a_later_range_cut_an_earlier_one`
  `tests/test_segments.py::test_normalize_paints_later_ranges_over_earlier_ones_like_range_by_range_painting`
- Found by: `search7 'heappush\([^,]+, *\(? *-'` (guide section 9, `heapq.heappop_max`; builder b3, after
  reopening the name under the "No shortfall" amendment)
- Trim script: `experiments/expC7/trimscripts/jasna_painted_segments.py`
  (`python3 -I <script> <clone at the pinned commit> experiments/expC7/repos/jasna_painted_segments`)

## Upstream files used

- `pyproject.toml`, `jasna/__init__.py`, `jasna/segments.py` (unchanged apart from the injection),
  `jasna/session_config.py`
- tests: `tests/test_segments.py`

## Trims (deletions only; no line added or rewritten)

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept.
- `tests/conftest.py` is left out (a session-wide autouse fixture imports torch; TensorRT / Tk set-up).
- Every other upstream file and directory is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/jasna/segments.py
+++ b/jasna/segments.py
@@ -135,12 +135,12 @@
     next_start = 0
     for left, right in zip(points, points[1:]):
         while next_start < len(by_start) and segments[by_start[next_start]].start <= left:
-            heapq.heappush(covering, -by_start[next_start])
+            heapq.heappush(covering, by_start[next_start])
             next_start += 1
-        while covering and segments[-covering[0]].end <= left:
+        while covering and segments[covering[0]].end <= left:
             heapq.heappop(covering)
         if covering and right - left > 1e-9:
-            pieces.append(replace(segments[-covering[0]], start=left, end=right))
+            pieces.append(replace(segments[covering[0]], start=left, end=right))
     return pieces
 
 
```

<!-- END injected diff -->
