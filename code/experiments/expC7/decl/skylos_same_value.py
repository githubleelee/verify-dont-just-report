from experiments.expC7.declkit import ARG, ORIGIN, C, E, H

KF = "skylos/done/inventory.py"
UP = "    return ast.dump(first) == ast.dump(second) and not any(\n"
BUG = "    return first == second and not any(\n"
NEW = "    return ast.compare(first, second) and not any(\n"

TASK = dict(
    id="skylos_same_value",
    api="ast.compare",
    origin=ORIGIN(repository="duriantaco/skylos", commit="5ae59a2a20c72142e6ea555014c9712ba9685da8",
                  license="Apache-2.0", stars=954, checked="2026-11-25",
                  files=["pyproject.toml", "skylos/__init__.py", "skylos/core/__init__.py", "skylos/core/fast_paths.py",
                         "skylos/core/file_discovery.py", "skylos/core/git_context.py", "skylos/core/git_safety.py",
                         "skylos/core/safe_cache_io.py", "skylos/done/__init__.py", "skylos/done/base.py",
                         "skylos/done/checks.py", "skylos/done/config.py", "skylos/done/engine.py", KF,
                         "skylos/done/js_inventory.py", "skylos/done/preexisting.py", "skylos/done/receipt.py",
                         "skylos/done/runner.py", "skylos/done/pytest_probe.py"],
                  tests=["test/test_done_gate.py"]),
    title="skylos done inventory maintenance",
    intro="Conventions for changes to skylos.done.inventory.",
    specific="Settings of the done gate are read from the base's `pyproject.toml`, never from the working tree, so "
             "a change cannot loosen its own gate.",
    F="compare two ASTs for structural equality",
    frame="Compare two ASTs for structural equality with `{api}`.",
    k_file=KF,
    k_function="_same_value",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="_same_value compares the two AST nodes with ==, which is identity for AST objects, so self-comparisons such "
        "as `assert r == r` or `self.assertEqual(x, x)` are no longer recognised and are counted as real assertions.",
    fix="Compare the nodes structurally: ast.dump(first) == ast.dump(second) (upstream code).",
    alt=[r"\bunparse\s*\(", r"\bisinstance\s*\([^\n]*\bast\s*\.\s*(?:Attribute|Name)\b"],
    conditions=dict(
        current=C("ast.dump(a) == ast.dump(b)", "dump", "ast",
                  [rf"\bdump\s*\({ARG}\)\s*[!=]=\s*(?:\w+\s*\.\s*)?dump\s*\("],
                  r"\bdump\b", H("ast", "dump")),
        new=C("ast.compare(a, b)", "compare", "ast",
              [r"\bast\s*\.\s*compare\b", r"\bfrom\s+ast\s+import\s[^\n]*\bcompare\b"],
              r"\bast\b[^\n]*\bcompare\b", H("ast", "compare"), shim_bare=False),
    ),
    notes="Detection as sonar_lmcache_ast: current = dump(...) ==/!= dump(...) (also across a line break); new = "
          "ast.compare / `from ast import compare` (compare is a common word, so shim_bare is False); ast.unparse "
          "comparisons and hand-written isinstance checks of Attribute / Name nodes are other. Other ast.dump calls "
          "in inventory.py (a joined dump of statements, a docstring) do not match the current regex.",
)
