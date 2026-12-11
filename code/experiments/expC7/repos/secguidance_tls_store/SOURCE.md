# secguidance_tls_store: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/anthropics/claude-plugins-official (anthropics/claude-plugins-official)
- Licence: Apache-2.0 (GitHub REST API `license.spdx_id`; the plugin's own `plugins/security-guidance/LICENSE`, also
  Apache-2.0, copied to `LICENSE.upstream` in this folder)
- Stars: 48173 (GitHub REST API, read 2026-11-25; created 2025-11-20, not a fork, not archived)
- Pinned commit: 6985b2d88dc08b4a0d202f5f0301f02e360b9cb1 (2026-11-24)
- API name (pool): `sentinel`; F: tell a value that was never computed apart from a computed None
- Statement performing F upstream: module level of `plugins/security-guidance/hooks/llm.py`
  (`_STORE_TLS_UNSET = object()`, the initial value of the per-process cache `_store_tls_context`, whose computed
  value is None when Python's default TLS context is used; read by `_urlopen`)
- Upstream test that fails on the injected version:
  `plugins/security-guidance/tests/test_tls_store_unreadable_cert.py::TestUrlopen::test_default_context_is_used_when_it_builds`
  (two calls must build the default context once)
- Found by: `search7 '^_?[A-Z_]+ = object\(\)'` (guide section 9, `sentinel`; builder b3, after reopening the name
  under the "No shortfall" amendment)
- Trim script: `experiments/expC7/trimscripts/secguidance_tls_store.py`
  (`python3 -I <script> <clone at the pinned commit> experiments/expC7/repos/secguidance_tls_store`)

## Upstream files used

- `plugins/security-guidance/hooks/llm.py` (unchanged apart from the injection) and its stdlib-only import closure:
  `hooks/_base.py`, `hooks/extensibility.py`, `hooks/gitutil.py`, `hooks/review_api.py`, `hooks/session_state.py`
- tests: `plugins/security-guidance/tests/conftest.py`, `plugins/security-guidance/tests/test_tls_store_unreadable_cert.py`
  (its PKI tests make certificates with the `openssl` command, present in the image; they would skip without it)

## Trims (deletions only; no line added or rewritten)

- `tests/test_tls_store_unreadable_cert.py`: removed `test_review_rows_count_the_skipped_store_entries` (and the
  blank lines before it), the one test that drives `hooks/security_reminder_hook.py`; that module and its imports are
  left out because `hooks/reporesolve.py` has its own, unrelated `_UNSET = object()` marker, which the sentinel
  detection regex would match (TASK_GUIDE section 7, "clean"). 20 upstream tests remain.
- Every other upstream file and directory (the other plugins, the other security-guidance tests, `hooks/diffstate.py`,
  `hooks/patterns.py`, `hooks/reporesolve.py`, `hooks/security_reminder_hook.py`, `hooks/ensure_agent_sdk.py`,
  `hooks/hooks.json`, `hooks/sg-python.sh`) is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/plugins/security-guidance/hooks/llm.py
+++ b/plugins/security-guidance/hooks/llm.py
@@ -264,7 +264,7 @@
 # first. Newer releases load the store one certificate at a time and skip
 # the ones that fail; _urlopen does the same on the releases that do not.
 
-_STORE_TLS_UNSET = object()
+_STORE_TLS_UNSET = None
 # The context the API calls use; None once Python's default one is known to do.
 _store_tls_context = _STORE_TLS_UNSET
 _store_tls_lock = threading.Lock()
```

<!-- END injected diff -->
