# crg_embedding_search: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/tirth8205/code-review-graph (tirth8205/code-review-graph)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 32946 (GitHub REST API, read 2026-11-25)
- Pinned commit: bbdda4b9e4b4818a9f04d7ef96ac0e50da13f208 (2026-11-12)
- API name (pool): `numpy.argsort(descending=)`; F: indices that sort an array in descending order
- Function performing F upstream: `EmbeddingStore.search` in `code_review_graph/embeddings.py`
  (`order = np.argsort(-all_scores, kind="stable")[:limit]`)
- Upstream tests that fail on the injected version (6), in `tests/test_embeddings.py`:
  `TestEmbeddingStoreSearch::test_matches_the_python_loop`,
  `TestEmbeddingStoreSearch::test_zero_norm_and_other_dimensions_score_zero_in_read_order`,
  `TestEmbeddingStoreVectorCache::test_a_commit_from_another_connection_refreshes_the_cache`,
  `TestEmbeddingStoreVectorCache::test_matches_the_python_loop`,
  `TestEmbeddingStoreVectorCache::test_uncommitted_rows_bypass_the_cache`,
  `TestEmbeddingStoreVectorCache::test_zero_norm_and_other_dimensions_score_zero_in_read_order`
- Search hit: `search7 'argsort\(-'`, repository line `code_review_graph/embeddings.py:1365`

## Upstream files used

- `pyproject.toml`; `code_review_graph/{__init__,constants,context_history,context_savings,embeddings,errors,graph,
  inheritance,migrations}.py` (the module-level import closure of `code_review_graph.embeddings`: standard library
  only; numpy and the embedding back ends are imported inside functions; networkx only under `TYPE_CHECKING`)
- tests: `tests/__init__.py`, `tests/conftest.py`, `tests/test_embeddings.py`

Trim script: `experiments/expC7/trimscripts/crg_embedding_search.py` (third argument:
`test_exhausted_retries_log_each_attempt_and_final_error`).

## Trims (deletions only; no line added or rewritten)

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept.
- The nine package modules: unchanged.
- `tests/conftest.py`: removed `import code_review_graph.tools` and the block after it that imports every tool module
  and `incremental` / `postprocessing` eagerly (not part of the mini-repository); the autouse home-isolation fixture,
  `pytest_configure` and the opt-in marker hook are kept.
- `tests/test_embeddings.py`: removed `TestGoogleEmbeddingProviderRetryLogging::test_exhausted_retries_log_each_attempt_and_final_error`.
  It passes upstream, but its captured `ERROR` log line (`code_review_graph.embeddings:embeddings.py:239 Gemini API
  request failed ...`) is printed by `-rA` and the shared pytest-output parser (`parse_pytest`, `^(?:FAILED|ERROR) `)
  read it as a failing test id, which put a bogus entry into `failing_before`.
- Every other file is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/code_review_graph/embeddings.py
+++ b/code_review_graph/embeddings.py
@@ -1362,7 +1362,7 @@
         if not names:
             return []
         # Stable, like list.sort(reverse=True): equal scores keep read order.
-        order = np.argsort(-all_scores, kind="stable")[:limit]
+        order = np.argsort(all_scores, kind="stable")[:limit]
         return [(names[i], float(all_scores[i])) for i in order]
 
     def _stream_scores(
```

<!-- END injected diff -->
