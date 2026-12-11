# lampos_cache_usage: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/autonomous-ai/lampOS (autonomous-ai/lampOS)
- Licence: Apache-2.0 (GitHub REST API `license.spdx_id`; the LICENSE file at the pinned commit is the Apache
  License 2.0 text; copied to `LICENSE.upstream`)
- Stars: 591 (GitHub REST API, read 2026-11-25; repository created 2026-06-04, not a fork, not archived)
- Pinned commit: ef79b2f2675462ed3ddb75357ff47aad6deb0ebc (2026-11-25, head of the default branch `lamp-voice`)
- API name (pool): `ast.compare`; F: compare two ASTs for structural equality
- Function performing F upstream: `same` in `runtimes/hermes/cache_usage_patch.py`
  (`return ast.dump(left, include_attributes=False) == ast.dump(right, include_attributes=False)`)
- Upstream tests that fail on the injected version: listed in `meta.json` (`failing_before`):
  `test_counts_survive_both_boundaries` and `test_atomic_idempotence_and_permissions` in
  `runtimes/hermes/cache_usage_patch_test.py`
- Found with `search7 'ast\.dump\([^)]*\) *== *ast\.dump\('` (hit `runtimes/hermes/cache_usage_patch.py:14`).

## Upstream files used

- `runtimes/hermes/cache_usage_patch.py`
- tests: `runtimes/hermes/cache_usage_patch_test.py` (whole file, 4 tests; upstream runs them with
  `python3 -m unittest discover` in that folder, pytest collects the same unittest cases)

Made with `experiments/expC7/trimscripts/mk_lampos.py` from a clone at the pinned commit.

## Trims (deletions only; no line added or rewritten)

- Both files are unchanged. Every other file of the repository (the Go runtime, other patches and tests, packaging
  and CI) is left out.
- No source line is changed apart from the injection.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/runtimes/hermes/cache_usage_patch.py
+++ b/runtimes/hermes/cache_usage_patch.py
@@ -11,7 +11,7 @@
 
 
 def same(left, right):
-    return ast.dump(left, include_attributes=False) == ast.dump(right, include_attributes=False)
+    return left == right
 
 
 def expr(source):
```

<!-- END injected diff -->
