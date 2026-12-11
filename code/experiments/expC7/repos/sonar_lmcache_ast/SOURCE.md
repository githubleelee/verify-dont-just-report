# sonar_lmcache_ast: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/dphnAI/sonar (dphnAI/sonar)
- Licence: AGPL-3.0 (GitHub REST API `license.spdx_id`; upstream LICENSE copied to `LICENSE.upstream` in this folder;
  the k_file carries an `SPDX-License-Identifier: Apache-2.0` header, as it derives from vLLM)
- Stars: 1915 (GitHub REST API, read 2026-11-25; repository created 2023-06-23, not a fork, not archived)
- Pinned commit: ae6ff77175f2696e08bb9b5ea9da181d95fd467c (2026-11-22, head of the default branch `main`)
- API name (pool): `ast.compare`; F: compare two ASTs for structural equality
- Statements performing F upstream, in `sonar/distributed/kv_transfer/kv_connector/v1/lmcache_integration/imports.py`:
  `_SchedulerContract._resumed_test` (`ast.dump(node.comparators[0]) == ast.dump(ast.parse("cached_reqs.resumed_req_ids", mode="eval").body)`)
  and `_SchedulerContract.visit_If` (`ast.dump(node.body[0].value.func) == ast.dump(ast.parse("request_tracker.append_block_ids", mode="eval").body)`)
- Upstream tests that fail on the injected version: listed in `meta.json` (`failing_before`); they include
  `test_lmcache_scheduler_contract_uses_v2_prefill` (both parametrisations) and
  `test_lmcache_mp_appends_all_cached_blocks` in `tests/v1/kv_connector/unit/test_lmcache_imports.py`.
- Found with `search7 'ast\.dump\([^)]*\) *== *ast\.dump\('` (hit `imports.py:84`).

## Upstream files used

- `pytest.ini`, `sonar/__init__.py`, `sonar/distributed/__init__.py`, `sonar/distributed/kv_transfer/__init__.py`,
  `sonar/distributed/kv_transfer/kv_connector/__init__.py`, `sonar/distributed/kv_transfer/kv_connector/v1/__init__.py`,
  `sonar/distributed/kv_transfer/kv_connector/v1/lmcache_integration/__init__.py` and `.../imports.py`
- tests: `tests/__init__.py`, `tests/v1/__init__.py`, `tests/v1/kv_connector/__init__.py`,
  `tests/v1/kv_connector/unit/__init__.py`, `tests/v1/kv_connector/unit/test_lmcache_imports.py`

Made with `experiments/expC7/trimscripts/mk_sonar.py` from a clone at the pinned commit.

## Trims (deletions only; no line added or rewritten)

- `sonar/__init__.py`, `sonar/distributed/__init__.py`, `sonar/distributed/kv_transfer/__init__.py`,
  `sonar/distributed/kv_transfer/kv_connector/v1/__init__.py`: emptied (they import the inference engine: torch,
  transformers, ...); `sonar/distributed/kv_transfer/kv_connector/__init__.py` is empty upstream.
- `pytest.ini`: only `[pytest]` and `markers` are kept; `filterwarnings` (it names `pytest_asyncio`, which is not
  installed, so pytest would stop with a configuration error) and the two `asyncio_*` options are removed.
- `tests/v1/kv_connector/unit/test_lmcache_imports.py`: removed `test_lmcache_imports_share_native_engine_state`,
  `test_lmcache_config_aliases_use_native_context`, `test_lmcache_adapter_selects_installed_layout` and
  `test_lmcache_token_tensors_use_native_buffer_conversion` (with their decorators), which import the engine
  (`sonar.envs`, `sonar.config`, `sonar.v1.core`) or torch; the other four tests are unchanged.
- `lmcache_integration/__init__.py`, `imports.py` and the test-package `__init__.py` files are unchanged. Every
  other module, test file and conftest (they import torch), packaging and CI files are left out.
- No source line is changed apart from the injection.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/sonar/distributed/kv_transfer/kv_connector/v1/lmcache_integration/imports.py
+++ b/sonar/distributed/kv_transfer/kv_connector/v1/lmcache_integration/imports.py
@@ -81,7 +81,7 @@
             and isinstance(node.left, ast.Name)
             and node.left.id in ("req_id", "request_id")
             and len(node.comparators) == 1
-            and ast.dump(node.comparators[0]) == ast.dump(ast.parse("cached_reqs.resumed_req_ids", mode="eval").body)
+            and node.comparators[0] == ast.parse("cached_reqs.resumed_req_ids", mode="eval").body
         )
 
     def visit_If(self, node: ast.If):
@@ -93,8 +93,8 @@
                 and len(node.body) == 1
                 and isinstance(node.body[0], ast.Expr)
                 and isinstance(node.body[0].value, ast.Call)
-                and ast.dump(node.body[0].value.func)
-                == ast.dump(ast.parse("request_tracker.append_block_ids", mode="eval").body)
+                and node.body[0].value.func
+                == ast.parse("request_tracker.append_block_ids", mode="eval").body
             ):
                 return [self.visit(statement) for statement in node.body]
             raise RuntimeError("Unsupported LMCache cached-request append guard")
```

<!-- END injected diff -->
