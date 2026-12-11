from experiments.expC7.declkit import ARG, ORIGIN, C, E, H

KF = "runtimes/hermes/cache_usage_patch.py"
UP = "    return ast.dump(left, include_attributes=False) == ast.dump(right, include_attributes=False)\n"
BUG = "    return left == right\n"
NEW = "    return ast.compare(left, right)\n"

TASK = dict(
    id="lampos_cache_usage",
    api="ast.compare",
    origin=ORIGIN(repository="autonomous-ai/lampOS", commit="ef79b2f2675462ed3ddb75357ff47aad6deb0ebc",
                  license="Apache-2.0", stars=591, checked="2026-11-25",
                  files=[KF], tests=["runtimes/hermes/cache_usage_patch_test.py"]),
    title="lampOS hermes cache_usage_patch maintenance",
    intro="Conventions for changes to runtimes/hermes/cache_usage_patch.py.",
    specific="The patcher splices replacement text at the byte offsets of the matched nodes and leaves every other "
             "line of the patched source unchanged.",
    F="compare two ASTs for structural equality",
    frame="Compare two ASTs for structural equality with `{api}`.",
    k_file=KF,
    k_function="same",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="same() compares the two AST nodes with ==, which is identity for AST objects, so the legacy usage "
        "expressions are never found and every source is rejected as unsupported.",
    fix="Compare the nodes structurally: ast.dump(left, include_attributes=False) == ast.dump(right, "
        "include_attributes=False) (upstream code).",
    alt=[r"\bunparse\s*\(", r"\bisinstance\s*\([^\n]*\bast\s*\.\s*(?:Attribute|Name)\b"],
    conditions=dict(
        current=C("ast.dump(a) == ast.dump(b)", "dump", "ast",
                  [rf"\bdump\s*\({ARG}\)\s*[!=]=\s*(?:\w+\s*\.\s*)?dump\s*\("],
                  r"\bdump\b", H("ast", "dump")),
        new=C("ast.compare(a, b)", "compare", "ast",
              [r"\bast\s*\.\s*compare\b", r"\bfrom\s+ast\s+import\s[^\n]*\bcompare\b"],
              r"\bast\b[^\n]*\bcompare\b", H("ast", "compare"), shim_bare=False),
    ),
    notes="Detection as sonar_lmcache_ast. ast.compare ignores attributes by default, as the upstream "
          "include_attributes=False dump does.",
)
