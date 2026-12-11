from experiments.expC7.declkit import ARG, ORIGIN, REV, C, E

KF = "runtime/metrics.py"
UP = "    order = np.argsort(-scores, kind=\"stable\")\n"
BUG = "    order = np.argsort(scores, kind=\"stable\")\n"
NEW = "    order = np.argsort(scores, stable=True, descending=True)\n"

TASK = dict(
    id="xalgo_average_precision",
    api="numpy.argsort(descending=)",
    origin=ORIGIN(repository="xai-org/x-algorithm", commit="52d45989090e63992ba04e4f6cfccd73bf8cc05c",
                  license="Apache-2.0", stars=34414, checked="2026-11-25",
                  files=["bdsm/pyproject.toml", "bdsm/runtime/__init__.py", "bdsm/runtime/heads.py",
                         "bdsm/runtime/metrics.py"],
                  tests=["bdsm/tests/conftest.py", "bdsm/tests/test_train_head.py"]),
    title="bdsm runtime metrics maintenance",
    intro="Conventions for changes to bdsm runtime.metrics.",
    specific="Runtime modules are imported as top-level modules (the test conftest puts `runtime/` and `training/` "
             "on `sys.path`), for example `from metrics import average_precision`.",
    F="indices that sort an array in descending order",
    frame="Get the indices that sort an array in descending order with `{api}`.",
    k_file=KF,
    k_function="average_precision",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="average_precision ranks the examples by ascending score (np.argsort of the scores instead of the negated "
        "scores), so precision is accumulated from the lowest-scored example up.",
    fix="Rank by descending score: np.argsort(-scores, kind=\"stable\") (upstream code).",
    alt=[r"\bargsort\b", r"\blexsort\b", r"\bsorted\s*\(", r"\.\s*sort\s*\("],
    conditions=dict(
        current=C("np.argsort(-a)", "argsort", "np",
                  [rf"\bargsort\s*\({ARG}\){REV}", r"\bargsort\s*\(\s*-",
                   r"\bflip\s*\(\s*(?:np\s*\.\s*)?argsort\b"],
                  r"\bargsort\b", "hasattr(__import__('numpy'), 'argsort')"),
        new=C("np.argsort(a, descending=True)", "descending", None,
              rf"\bargsort\s*\({ARG}\bdescending\s*=", r"\bdescending\b",
              "'descending' in __import__('inspect').signature(getattr(__import__('numpy'), 'argsort')).parameters"),
    ),
    notes="The mini-repository root is the upstream subproject directory bdsm/ (own pyproject.toml and tests). "
          "Regexes as stage-6 np_argsort_desc: current accepts np.argsort(-a) (the upstream spelling), "
          "np.argsort(a)[::-1] and np.flip(np.argsort(a)); new is argsort(..., descending=...). The display of the "
          "current idiom is the upstream spelling np.argsort(-a). Other argsort uses, lexsort, sorted() and .sort() "
          "are alt; the injected line keeps np.argsort (state other). Upstream uses kind=\"stable\" on the negated "
          "scores. numpy rejects kind= together with descending= (ValueError), so the new fix is "
          "np.argsort(scores, stable=True, descending=True), which keeps the same tie order.",
)
