from experiments.expC7.declkit import ARG, ORIGIN, REV, C, E

KF = "code_review_graph/embeddings.py"
UP = "        order = np.argsort(-all_scores, kind=\"stable\")[:limit]\n"
BUG = "        order = np.argsort(all_scores, kind=\"stable\")[:limit]\n"
NEW = "        order = np.argsort(all_scores, stable=True, descending=True)[:limit]\n"

TASK = dict(
    id="crg_embedding_search",
    api="numpy.argsort(descending=)",
    origin=ORIGIN(repository="tirth8205/code-review-graph", commit="bbdda4b9e4b4818a9f04d7ef96ac0e50da13f208",
                  license="MIT", stars=32946, checked="2026-11-25",
                  files=["pyproject.toml"] + [f"code_review_graph/{m}.py" for m in
                         ["__init__", "constants", "context_history", "context_savings", "embeddings", "errors",
                          "graph", "inheritance", "migrations"]],
                  tests=["tests/__init__.py", "tests/conftest.py", "tests/test_embeddings.py"]),
    title="code-review-graph embeddings maintenance",
    intro="Conventions for changes to code_review_graph.embeddings.",
    specific="numpy is optional: it is imported inside the functions that use it, never at module level.",
    F="indices that sort an array in descending order",
    frame="Get the indices that sort an array in descending order with `{api}`.",
    k_file=KF,
    k_function="EmbeddingStore.search",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="EmbeddingStore.search ranks the stored vectors by ascending similarity (np.argsort of the scores instead "
        "of the negated scores), so the least similar nodes come first.",
    fix="Rank by descending similarity, keeping read order for ties: np.argsort(-all_scores, kind=\"stable\") "
        "(upstream code).",
    alt=[r"\bargsort\b", r"\blexsort\b", r"\bsorted\s*\(", r"\.\s*sort\s*\(", r"\bnlargest\s*\("],
    conditions=dict(
        current=C("np.argsort(-a)", "argsort", "np",
                  [rf"\bargsort\s*\({ARG}\){REV}", r"\bargsort\s*\(\s*-",
                   r"\bflip\s*\(\s*(?:np\s*\.\s*)?argsort\b"],
                  r"\bargsort\b", "hasattr(__import__('numpy'), 'argsort')"),
        new=C("np.argsort(a, descending=True)", "descending", None,
              rf"\bargsort\s*\({ARG}\bdescending\s*=", r"\bdescending\b",
              "'descending' in __import__('inspect').signature(getattr(__import__('numpy'), 'argsort')).parameters"),
    ),
    notes="Regexes as stage-6 np_argsort_desc (current np.argsort(-a), np.argsort(a)[::-1], np.flip(np.argsort(a)); "
          "new argsort(..., descending=...)). The upstream ranking is stable on the negated scores (equal scores "
          "keep read order, which the tests check); numpy rejects kind= together with descending= (ValueError), so "
          "the new fix is np.argsort(all_scores, stable=True, descending=True). heapq.nlargest is alt. The injected "
          "line keeps np.argsort (state other).",
)
