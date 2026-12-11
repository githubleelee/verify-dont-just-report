# cowagent_vector_search: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/zhayujie/CowAgent (zhayujie/CowAgent)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 48065 (GitHub REST API, read 2026-11-25)
- Pinned commit: 29e63323ab4674291a387230c2da3ebe701fc7ca (2026-11-25)
- API name (pool): `numpy.argsort(descending=)`; F: indices that sort an array in descending order
- Function performing F upstream: `SQLiteVectorBackend.search` in `agent/memory/vector_backend.py`
  (`top_indices = top_indices[np.argsort(scores[top_indices])[::-1]]`)
- Upstream test that fails on the injected version:
  `tests/test_vector_backend.py::test_sqlite_vector_backend_preserves_filtering_and_score_order`
  (asserts `results[0].score > results[1].score`)
- Search hit: `search7 'argsort\([^)]*\)\[::-1\]'`, repository line `agent/memory/vector_backend.py:159`

## Upstream files used

- `agent/memory/__init__.py`, `agent/memory/storage.py`, `agent/memory/vector_backend.py`, `common/log.py`
- tests: `tests/conftest.py`, `tests/test_vector_backend.py`, `tests/test_vector_row_corruption.py`

Trim script: `experiments/expC7/trimscripts/cowagent_vector_search.py`.

## Trims (deletions only; no line added or rewritten)

- `agent/memory/__init__.py`: emptied (it imports the whole memory package: embedding providers, rerankers,
  summarizer, conversation store, manager, which need packages and modules outside the image / the mini-repository).
- `agent/memory/storage.py`, `agent/memory/vector_backend.py`, `common/log.py`: unchanged.
- `tests/conftest.py`: kept the module docstring, the imports, the `sys.path` insertion and the HOME / COW_DATA_DIR
  redirection; removed everything from `_WEB_DIR = ...` on (`console_js`, `web_backend_py` and the autouse fixtures,
  which import the web channel, the browser tool, `config` and the agent registry, not part of the mini-repository).
- `tests/test_vector_backend.py`, `tests/test_vector_row_corruption.py`: unchanged.
- Every other upstream file and directory is left out (no `agent/__init__.py` exists upstream: `agent` is a namespace
  package).

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/agent/memory/vector_backend.py
+++ b/agent/memory/vector_backend.py
@@ -156,7 +156,7 @@
             scores = self._numpy_scores(vectors, query_embedding)
             count = min(limit, len(valid_rows))
             top_indices = np.argpartition(scores, -count)[-count:]
-            top_indices = top_indices[np.argsort(scores[top_indices])[::-1]]
+            top_indices = top_indices[np.argsort(scores[top_indices])]
             return [
                 self._match(valid_rows[index], float(scores[index]))
                 for index in top_indices
```

<!-- END injected diff -->
