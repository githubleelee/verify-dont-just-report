from experiments.expC7.declkit import ARG, ORIGIN, REV, C, E, H, KW

KF = "src/fklearn/validation/evaluators.py"
UP = "    ideal_cum_gain = np.sort(test_data[target_column])[::-1][:k]\n"
BUG = "    ideal_cum_gain = np.sort(test_data[target_column])[:k]\n"
NEW = "    ideal_cum_gain = np.sort(test_data[target_column], descending=True)[:k]\n"

TASK = dict(
    id="fklearn_ndcg_sort",
    api="numpy.sort(descending=)",
    origin=ORIGIN(repository="nubank/fklearn", commit="eee9c0f86970d840925622cbfac6b8331b66f9c4", license="Apache-2.0",
                  stars=1549, checked="2026-11-25",
                  files=["pyproject.toml", "src/fklearn/__init__.py", "src/fklearn/types/__init__.py",
                         "src/fklearn/types/types.py", "src/fklearn/validation/__init__.py", KF],
                  tests=["tests/__init__.py", "tests/validation/__init__.py", "tests/validation/test_evaluators.py"]),
    title="fklearn evaluators maintenance",
    intro="Conventions for changes to fklearn.validation.evaluators.",
    specific="Every evaluator returns a log dict keyed by `eval_name`, which defaults to `<evaluator name>__<target column>`.",
    F="sort an array in descending order",
    frame="Sort arrays in descending order with `{api}`.",
    k_file=KF,
    k_function="ndcg_evaluator",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="ndcg_evaluator sorts the target ascending for the ideal ranking (np.sort without the reversal), so the "
        "ideal DCG is too small and NDCG is wrong.",
    fix="Sort the target in descending order for the ideal ranking: np.sort(test_data[target_column])[::-1][:k] "
        "(upstream code).",
    alt=[r"\bsorted\s*\(", r"\.\s*sort_values\s*\(", r"\.\s*sort\s*\(", r"\bnlargest\s*\("],
    conditions=dict(
        current=C("np.sort(a)[::-1]", "sort", "np",
                  [rf"\bsort\s*\({ARG}\){REV}", r"-\s*(?:np\s*\.\s*)?sort\s*\(\s*-",
                   r"\bflip\s*\(\s*(?:np\s*\.\s*)?sort\b"],
                  r"\bsort\b", H("numpy", "sort")),
        new=C("np.sort(a, descending=True)", "descending", None,
              rf"\b(?:np|numpy)\s*\.\s*sort\s*\({ARG}\bdescending\s*=", r"\bdescending\b",
              KW("numpy", "sort", "descending")),
    ),
    notes="Regexes as stage-6 np_sort_desc: current accepts np.sort(a)[::-1], -np.sort(-a) and np.flip(np.sort(a)); "
          "new needs the np./numpy. prefix. The same function ranks predictions with np.argsort(...)[::-1] "
          "(argsort, not F; `\\bsort` does not match inside `argsort`), so argsort is not an alt pattern here.",
)
