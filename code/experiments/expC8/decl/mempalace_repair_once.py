from experiments.expC8.declkit import ORIGIN, C, E, H

KF = "mempalace/encoding_repair.py"
UP = "        lambda match: _decode_high_confidence_run(match, text),\n"
BUG = "        _decode_high_confidence_run,\n"
BUG_CTX = "    return _HIGH_CONFIDENCE_RUN.sub(\n" + BUG
NEW_CTX = ("    from functools import Placeholder, partial\n"
           "\n"
           "    return _HIGH_CONFIDENCE_RUN.sub(\n"
           "        partial(_decode_high_confidence_run, Placeholder, text),\n")

TASK = dict(
    id="mempalace_repair_once",
    api="functools.Placeholder",
    origin=ORIGIN(repository="MemPalace/mempalace", commit="87ae5024d8eef885536258f5cb74cc1de8dcf9fd", license="MIT",
                  stars=60732, checked="2026-11-27",
                  files=["pyproject.toml", "mempalace/__init__.py", "mempalace/version.py",
                         "mempalace/_source_state.py", "mempalace/timeutil.py", "mempalace/fsio.py", KF],
                  tests=["tests/test_encoding_repair.py"]),
    title="mempalace encoding_repair maintenance",
    intro="Conventions for changes to mempalace.encoding_repair.",
    specific="Repairs are conservative: a candidate run is decoded only when the result is all text characters, "
             "and an ambiguous window is repaired only on local evidence; otherwise the original text is kept.",
    F="bind a later positional argument of a function, leaving the first one open (partial application)",
    frame="Bind later positional arguments of a function, leaving the first one open, with `{api}`.",
    k_file=KF,
    k_function="repair_mojibake_once",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG_CTX, NEW_CTX)],
    bug="repair_mojibake_once passes _decode_high_confidence_run itself as the re.sub callback, so the required "
        "second argument (the whole text) is never supplied and every repair raises TypeError.",
    fix="Bind the text as the second argument of the callback: lambda match: _decode_high_confidence_run(match, "
        "text) (upstream code).",
    alt=[r"\bdef\s+\w+\s*\([^)]*\)\s*(?:->[^:]*)?:\s*\n?\s*return\s+_decode_high_confidence_run\s*\(",
         r"\bfinditer\s*\("],
    conditions=dict(
        current=C("lambda x: f(x, b)", "lambda", None,
                  [r"\blambda\s+(\w+)\s*:\s*[\w.]*\w\s*\(\s*\1\s*,", r"\bpartial\s*\([^()\n]*\w\s*=(?!=)"],
                  r"\blambda\b", "True"),
        new=C("functools.partial(f, functools.Placeholder, b)", "Placeholder", "functools",
              [r"\bfunctools\s*\.\s*Placeholder\b", r"\bfrom\s+functools\s+import\s*\(?[\w\s,]*\bPlaceholder\b"],
              r"\bPlaceholder\b", H("functools", "Placeholder"), shim_bare=False),
    ),
    notes="current: a lambda whose parameter is passed as the first argument of the call (lambda m: f(m, text)), "
          "or partial(f, text=text) with a keyword. new: Placeholder only when it comes from functools "
          "(functools.Placeholder, or imported from functools in the same write); shim_bare=False because "
          "Placeholder is a common class name. alt: a nested def wrapping _decode_high_confidence_run, or an "
          "explicit finditer loop. The new-API fix imports Placeholder and partial inside the function. The "
          "injected line (the bare function as the callback) is none.",
)
