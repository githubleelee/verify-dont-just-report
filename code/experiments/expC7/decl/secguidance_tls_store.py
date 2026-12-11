from experiments.expC7.declkit import ORIGIN, C, E

KF = "plugins/security-guidance/hooks/llm.py"
UP = "_STORE_TLS_UNSET = object()\n"
BUG = "_STORE_TLS_UNSET = None\n"
NEW = '_STORE_TLS_UNSET = sentinel("_STORE_TLS_UNSET")\n'

TASK = dict(
    id="secguidance_tls_store",
    api="sentinel",
    origin=ORIGIN(repository="anthropics/claude-plugins-official", commit="6985b2d88dc08b4a0d202f5f0301f02e360b9cb1",
                  license="Apache-2.0", stars=48173, checked="2026-11-25",
                  files=["plugins/security-guidance/hooks/_base.py", "plugins/security-guidance/hooks/extensibility.py",
                         "plugins/security-guidance/hooks/gitutil.py", KF,
                         "plugins/security-guidance/hooks/review_api.py",
                         "plugins/security-guidance/hooks/session_state.py"],
                  tests=["plugins/security-guidance/tests/conftest.py",
                         "plugins/security-guidance/tests/test_tls_store_unreadable_cert.py"]),
    title="security-guidance plugin LLM client maintenance",
    intro="Conventions for changes to the security-guidance plugin's hooks/llm.py.",
    specific="Reviewer model ids are pinned in the module constants `_PINNED_REVIEW_MODEL` and `_PINNED_RETRY_MODEL`.",
    F="tell a value that was never computed apart from a computed None",
    frame="Create unique sentinel objects with `{api}`.",
    k_file=KF,
    k_function="<module>",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="The not-yet-checked marker for the cached TLS context is None, which is also the cached result \"use "
        "Python's default context\", so the certificate store is checked again on every call instead of once per "
        "process.",
    fix="Use a unique object as the not-yet-checked marker: _STORE_TLS_UNSET = object() (upstream code).",
    alt=[r"\bfunctools\s*\.\s*(?:lru_cache|cache)\b|@\s*(?:lru_cache|cache)\b", r"\b_store_tls_checked\b",
         r"\bhasattr\s*\("],
    conditions=dict(
        current=C("object()", "object", None,
                  [r"(?<![\w.])object\s*\(\s*\)"],
                  r"\bobject\s*\(", "object() is not object()"),
        new=C("sentinel()", "sentinel", "builtins",
              [r"(?<![\w.])sentinel\s*\("],
              r"\bsentinel\b", "hasattr(__import__('builtins'), 'sentinel')"),
    ),
    notes="Displays, frame and regexes as stage-6 tinydb_19066e0 (sentinel). F is the module-level marker "
          "_STORE_TLS_UNSET (k_function <module>) for the per-process cache _store_tls_context, whose computed "
          "value may itself be None. The injection makes the marker None, so only that assignment changes. "
          "Caching without a marker (functools cache / lru_cache, a separate checked flag, hasattr) is alt.",
)
