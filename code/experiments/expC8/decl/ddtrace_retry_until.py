from experiments.expC8.declkit import ARG, ORIGIN, REV, C, E, H, KW  # noqa: F401

KF = "ddtrace/internal/utils/retry.py"
_A = "    after: t.Union[int, float, t.Iterable[t.Union[int, float]]],\n"
_B = "    initial_wait: float = 1.0,\n"
UP = "    until: t.Callable[[t.Any], bool] = lambda result: result is None,\n"
BUG = "    until: t.Callable[[t.Any], bool] = lambda result: not result,\n"
NEW = "    until: t.Callable[[t.Any], bool] = operator.is_none,\n"

_NOT = r"(?!\s*(?:or|and|if|else)\b)"

TASK = dict(
    id="ddtrace_retry_until",
    api="operator.is_none",
    origin=ORIGIN(repository="DataDog/dd-trace-py", commit="257b9552dafb29ef7b288bf45ac5f816c1bb5f2e",
                  license="Apache-2.0", stars=655, checked="2026-11-27",
                  files=["ddtrace/__init__.py", "ddtrace/internal/__init__.py", "ddtrace/internal/utils/__init__.py",
                         KF],
                  tests=["tests/__init__.py", "tests/internal/__init__.py", "tests/internal/test_utils_retry.py"]),
    title="ddtrace internal.utils.retry maintenance",
    intro="Conventions for changes to ddtrace.internal.utils.retry.",
    specific="When no attempt is accepted, `retry` re-raises the last exception if the last attempt raised, and "
             "otherwise raises `RetryError` with the last result.",
    F="test whether a value is None",
    frame="Test whether a value is None with `{api}`.",
    k_file=KF,
    k_function=["retry", "fibonacci_backoff_with_jitter"],
    inject=[E(KF, _A + UP, _A + BUG), E(KF, _B + UP, _B + BUG)],
    new_fix=[E(KF, "from itertools import repeat\nimport random\n",
               "from itertools import repeat\nimport operator\nimport random\n"),
             E(KF, _A + BUG, _A + NEW), E(KF, _B + BUG, _B + NEW)],
    bug="The default `until` predicate of retry and fibonacci_backoff_with_jitter accepts every falsy result, so a "
        "call that returns 0, '' or False stops the retries instead of only a call that returns None.",
    fix="Accept a result only when it is None: `until=lambda result: result is None` in both functions "
        "(upstream code).",
    alt=[r"\blambda\s+(\w+)\s*:\s*\1\s*==\s*None\b", r"\blambda\s+(\w+)\s*:\s*not\s+\1\b",
         r"\boperator\s*\.\s*(?:is_|eq)\b", r"\bNoneType\b", r"\bisinstance\s*\("],
    conditions=dict(
        current=C("lambda v: v is None", "lambda", None,
                  [r"\blambda\s+(\w+)\s*:\s*\1\s+is\s+None\b" + _NOT,
                   r"\blambda\s+(\w+)\s*:\s*None\s+is\s+\1\b" + _NOT,
                   r"\bdef\s+\w+\s*\(\s*(\w+)[^)]*\)[^:\n]*:\s*\n?\s*return\s+\1\s+is\s+None\b" + _NOT,
                   r"\bpartial\s*\(\s*(?:operator\s*\.\s*)?is_\s*,\s*None\s*\)"],
                  r"\blambda\s+\w+\s*:\s*\w+\s+is\s+None\b", "True"),
        new=C("operator.is_none", "is_none", "operator",
              [r"\boperator\s*\.\s*is_none\b", r"\bfrom\s+operator\s+import\s+[^\n]*\bis_none\b"],
              r"\boperator\b[^\n]*\bis_none\b|['\"]is_none['\"]", H("operator", "is_none")),
    ),
    notes="F is the default `until` predicate (accept a result that is None) of retry and of "
          "fibonacci_backoff_with_jitter, which repeats the same default; both are injected, so k_function lists "
          "both and the clean check holds. Detection as zarrmeta_null_scalar: current = a lambda (or a def that "
          "returns) `x is None` outside an or / and / conditional expression, or partial(operator.is_, None); new = "
          "operator.is_none or is_none imported from operator; the new-API fix adds `import operator` (the module "
          "does not import it). Injection `lambda result: not result`; test_retry_after_iter (results 0, 1, ...) "
          "then returns 0 at the first attempt instead of raising RetryError. The alt `lambda v: not v` matches the "
          "injected lines (state other).",
)
