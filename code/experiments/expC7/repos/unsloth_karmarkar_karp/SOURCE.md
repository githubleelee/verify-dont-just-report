# unsloth_karmarkar_karp: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/unslothai/unsloth (unslothai/unsloth)
- Licence: AGPL-3.0-only. The repository is dual-licensed (GitHub reports Apache-2.0 for `LICENSE`; the README says
  optional components are AGPL-3.0); the file used here, `unsloth/utils/token_budget.py`, carries the header
  `SPDX-License-Identifier: AGPL-3.0-only`, so its AGPL text (`COPYING`) is copied to `LICENSE.upstream`.
- Stars: 80220 (GitHub REST API, read 2026-11-25)
- Pinned commit: f5e7d2be76d583cd1416813bb58200d746356db5 (2026-11-25)
- API name (pool): `heapq.heappop_max`; F: pop the largest item from a max-heap
- Function performing F upstream: `karmarkar_karp` in `unsloth/utils/token_budget.py` (largest differencing method:
  `heapq.heappush(heap, (-(sets[0][0] - sets[-1][0]), next(counter), sets))` in the nested `push`, then
  `heapq.heappop(heap)` twice per step: a max-heap on the spread through negated keys)
- Upstream test that fails on the injected version:
  `tests/test_token_budget_batches.py::test_karmarkar_karp_equal_size_and_classic_example` (classic example sums
  `[14, 16]` and an equal-size spread below 5%); the 20 parametrisations of
  `test_karmarkar_karp_is_a_partition_close_to_optimal` still pass (their bound is loose)
- Found by: `search7 'heappush\([^,]+, *\(? *-'` (guide section 9, `heapq.heappop_max` search strings; builder b3)
- Trim script: `experiments/expC7/trimscripts/unsloth_karmarkar_karp.py`
  (`python3 -I <script> <clone at the pinned commit> experiments/expC7/repos/unsloth_karmarkar_karp`)

## Upstream files used

- `unsloth/utils/token_budget.py`
- tests: `tests/__init__.py`, `tests/test_token_budget_batches.py` (loads the module by file path, not through the
  `unsloth` package)

## Trims (deletions only; no line added or rewritten)

- `unsloth/utils/token_budget.py`: removed `import torch` and every top-level function and class except
  `karmarkar_karp` (`_more_even`, `balance_step_indices`, `balance_label_steps`, `TokenBalancedSampler`, the batch
  splitting and trainer-installation helpers: they use torch, not in the image); the module docstring, the other
  imports, `__all__` and the module constants are kept, except `_RATIO_METRICS` (a dict of lambdas over removed
  helpers such as `_entropy_count`; its comment line stays). `karmarkar_karp` is unchanged apart from the injection.
- `tests/test_token_budget_batches.py`: removed the module-level `torch = pytest.importorskip("torch")` and every
  test, helper and class except `_sums`, `_best_spread`, `test_karmarkar_karp_is_a_partition_close_to_optimal` and
  `test_karmarkar_karp_equal_size_and_classic_example` (the others build torch tensors, samplers or models).
- `pyproject.toml` is left out (its pytest `testpaths = ["tests/security"]` and `addopts` marker filter select other
  tests); `tests/conftest.py` is left out (it pre-loads torch / unsloth_zoo test isolation).
- Every other upstream file and directory is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/unsloth/utils/token_budget.py
+++ b/unsloth/utils/token_budget.py
@@ -57,7 +57,7 @@
 
     def push(sets):
         sets.sort(key = lambda s: (s[0], len(s[1]), s[1]), reverse = True)
-        heapq.heappush(heap, (-(sets[0][0] - sets[-1][0]), next(counter), sets))
+        heapq.heappush(heap, (sets[0][0] - sets[-1][0], next(counter), sets))
 
     if equal_size:
         for start in range(0, n, k):
```

<!-- END injected diff -->
