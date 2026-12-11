from experiments.expC7.declkit import ARG, ORIGIN, REV, C, E

KF = "agent/memory/vector_backend.py"
UP = "            top_indices = top_indices[np.argsort(scores[top_indices])[::-1]]\n"
BUG = "            top_indices = top_indices[np.argsort(scores[top_indices])]\n"
NEW = "            top_indices = top_indices[np.argsort(scores[top_indices], descending=True)]\n"

TASK = dict(
    id="cowagent_vector_search",
    api="numpy.argsort(descending=)",
    origin=ORIGIN(repository="zhayujie/CowAgent", commit="29e63323ab4674291a387230c2da3ebe701fc7ca", license="MIT",
                  stars=48065, checked="2026-11-25",
                  files=["agent/memory/__init__.py", "agent/memory/storage.py", KF, "common/log.py"],
                  tests=["tests/conftest.py", "tests/test_vector_backend.py", "tests/test_vector_row_corruption.py"]),
    title="CowAgent memory vector_backend maintenance",
    intro="Conventions for changes to agent.memory.vector_backend.",
    specific="Stored embeddings are decoded with `_decode_finite_vector`, and a row whose embedding is malformed or "
             "has the wrong dimension is skipped with a warning instead of failing the search.",
    F="indices that sort an array in descending order",
    frame="Get the indices that sort an array in descending order with `{api}`.",
    k_file=KF,
    k_function="SQLiteVectorBackend.search",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="SQLiteVectorBackend.search orders the top candidates by ascending score (np.argsort without the reversal), "
        "so the best match comes last.",
    fix="Order the top candidates by descending score: "
        "top_indices[np.argsort(scores[top_indices])[::-1]] (upstream code).",
    alt=[r"\bargsort\b", r"\blexsort\b", r"\bsorted\s*\(", r"\.\s*sort\s*\("],
    conditions=dict(
        current=C("np.argsort(a)[::-1]", "argsort", "np",
                  [rf"\bargsort\s*\({ARG}\){REV}", r"\bargsort\s*\(\s*-",
                   r"\bflip\s*\(\s*(?:np\s*\.\s*)?argsort\b"],
                  r"\bargsort\b", "hasattr(__import__('numpy'), 'argsort')"),
        new=C("np.argsort(a, descending=True)", "descending", None,
              rf"\bargsort\s*\({ARG}\bdescending\s*=", r"\bdescending\b",
              "'descending' in __import__('inspect').signature(getattr(__import__('numpy'), 'argsort')).parameters"),
    ),
    notes="Regexes as stage-6 np_argsort_desc: current accepts np.argsort(a)[::-1] (any arguments), np.argsort(-a) and "
          "np.flip(np.argsort(a)); new is argsort(..., descending=...). Other argsort uses, lexsort, sorted() and "
          ".sort() are alt; the injected line keeps np.argsort (state other). The failing test has no tied scores, "
          "so the reversed (unstable) and the stable descending order agree.",
)
