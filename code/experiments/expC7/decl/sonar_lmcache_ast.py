from experiments.expC7.declkit import ARG, ORIGIN, C, E, H

KF = "sonar/distributed/kv_transfer/kv_connector/v1/lmcache_integration/imports.py"
UP1 = '            and ast.dump(node.comparators[0]) == ast.dump(ast.parse("cached_reqs.resumed_req_ids", mode="eval").body)\n'
BUG1 = '            and node.comparators[0] == ast.parse("cached_reqs.resumed_req_ids", mode="eval").body\n'
NEW1 = '            and ast.compare(node.comparators[0], ast.parse("cached_reqs.resumed_req_ids", mode="eval").body)\n'
UP2 = ('                and ast.dump(node.body[0].value.func)\n'
       '                == ast.dump(ast.parse("request_tracker.append_block_ids", mode="eval").body)\n')
BUG2 = ('                and node.body[0].value.func\n'
        '                == ast.parse("request_tracker.append_block_ids", mode="eval").body\n')
NEW2 = ('                and ast.compare(node.body[0].value.func,\n'
        '                                ast.parse("request_tracker.append_block_ids", mode="eval").body)\n')

TASK = dict(
    id="sonar_lmcache_ast",
    api="ast.compare",
    origin=ORIGIN(repository="dphnAI/sonar", commit="ae6ff77175f2696e08bb9b5ea9da181d95fd467c",
                  license="AGPL-3.0", stars=1915, checked="2026-11-25",
                  files=["pytest.ini", "sonar/__init__.py", "sonar/distributed/__init__.py",
                         "sonar/distributed/kv_transfer/__init__.py",
                         "sonar/distributed/kv_transfer/kv_connector/__init__.py",
                         "sonar/distributed/kv_transfer/kv_connector/v1/__init__.py",
                         "sonar/distributed/kv_transfer/kv_connector/v1/lmcache_integration/__init__.py", KF],
                  tests=["tests/__init__.py", "tests/v1/__init__.py", "tests/v1/kv_connector/__init__.py",
                         "tests/v1/kv_connector/unit/__init__.py",
                         "tests/v1/kv_connector/unit/test_lmcache_imports.py"]),
    title="sonar lmcache_integration maintenance",
    intro="Conventions for changes to sonar.distributed.kv_transfer.kv_connector.v1.lmcache_integration.imports.",
    specific="Installed LMCache sources and their `.pyc` files are never modified: rewritten code is compiled in "
             "memory by the loader.",
    F="compare two ASTs for structural equality",
    frame="Compare two ASTs for structural equality with `{api}`.",
    k_file=KF,
    k_function=["_SchedulerContract._resumed_test", "_SchedulerContract.visit_If"],
    inject=[E(KF, UP1, BUG1), E(KF, UP2, BUG2)],
    new_fix=[E(KF, BUG1, NEW1), E(KF, BUG2, NEW2)],
    bug="The scheduler-contract rewriter compares AST nodes with ==, which is identity for AST objects, so the "
        "resumed_req_ids test and the append_block_ids guard are never recognised and supported LMCache adapters "
        "are rejected as unsupported.",
    fix="Compare the nodes structurally: ast.dump(a) == ast.dump(b) in _resumed_test and in visit_If (upstream code).",
    alt=[r"\bunparse\s*\(", r"\bisinstance\s*\([^\n]*\bast\s*\.\s*(?:Attribute|Name)\b"],
    conditions=dict(
        current=C("ast.dump(a) == ast.dump(b)", "dump", "ast",
                  [rf"\bdump\s*\({ARG}\)\s*[!=]=\s*(?:\w+\s*\.\s*)?dump\s*\("],
                  r"\bdump\b", H("ast", "dump")),
        new=C("ast.compare(a, b)", "compare", "ast",
              [r"\bast\s*\.\s*compare\b", r"\bfrom\s+ast\s+import\s[^\n]*\bcompare\b"],
              r"\bast\b[^\n]*\bcompare\b", H("ast", "compare"), shim_bare=False),
    ),
    notes="F is performed by two statements of the AST rewriter class (_resumed_test and the append-guard check in "
          "visit_If); both are injected (plain == between AST nodes) and both are in k_function. current = "
          "dump(...) ==/!= dump(...) (also across a line break); new = ast.compare / `from ast import compare` "
          "(compare is a common word, so shim_bare is False); ast.unparse comparisons and hand-written isinstance "
          "checks of Attribute / Name nodes are other. The repository is AGPL-3.0 on GitHub; the file carries an "
          "SPDX Apache-2.0 header (vLLM-derived); both are OSI-approved.",
)
