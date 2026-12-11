from experiments.expC7.declkit import ORIGIN, C, E, KW

KF = "renpy/ecsign.py"
UP = ('    b64 = base64.b64encode(der_bytes).decode("ascii")\n'
      '    lines = [b64[i:i+64] for i in range(0, len(b64), 64)]\n'
      '    res = "-----BEGIN " + header + "-----\\n" + "\\n".join(lines) + "\\n-----END " + header + "-----\\n"\n')
BUG = ('    b64 = base64.b64encode(der_bytes).decode("ascii")\n'
       '    res = "-----BEGIN " + header + "-----\\n" + b64 + "\\n-----END " + header + "-----\\n"\n')
NEW = ('    b64 = base64.b64encode(der_bytes, wrapcol=64).decode("ascii")\n'
       '    res = "-----BEGIN " + header + "-----\\n" + b64 + "\\n-----END " + header + "-----\\n"\n')

TASK = dict(
    id="renpy_wrap_pem",
    api="base64.b64encode(wrapcol=)",
    origin=ORIGIN(repository="renpy/renpy", commit="28cae7246ebdd3e80c566a1f72d64f4f69e2bf35", license="MIT",
                  stars=7061, checked="2026-11-25",
                  files=["pyproject.toml", "renpy/__init__.py", KF, "launcher/game/renpy_ecdsa_public.pem"],
                  tests=["testcases/pytests/__init__.py", "testcases/pytests/test_ecsign.py"]),
    title="renpy ecsign maintenance",
    intro="Conventions for changes to renpy.ecsign.",
    specific="DER structures are parsed and built with the module's own `_der_*` helpers; malformed input raises "
             "`ValueError`.",
    F="base64 text wrapped at a fixed line width (64 columns, PEM)",
    frame="Wrap base64 text at a fixed line width with `{api}`.",
    k_file=KF,
    k_function="_wrap_pem",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="_wrap_pem writes the whole base64 body of the PEM on one line instead of 64-column lines, so the PEM text "
        "differs from the standard layout (and from the launcher's public key file).",
    fix="Split the base64 body into 64-character lines: [b64[i:i+64] for i in range(0, len(b64), 64)] joined with "
        "newlines (upstream code).",
    alt=[r"\bencodebytes\b", r"(?<![\w.])(?:wrap|fill)\s*\(", r"\bb64\s*\[\s*\w+\s*:\s*\w+\s*\+\s*64\s*\]",
         r"\bwhile\b[^\n]*\blen\s*\(\s*b64\s*\)"],
    conditions=dict(
        current=C("[s[i:i+64] for i in range(0, len(s), 64)]", "range", None,
                  [r"\bfor\s+\w+\s+in\s+range\s*\(\s*0\s*,\s*len\s*\(\s*\w+\s*\)\s*,\s*\w+\s*\)",
                   r"\btextwrap\s*\.\s*(?:wrap|fill)\s*\("],
                  r"\brange\s*\(\s*0\s*,\s*len\b|\btextwrap\b", "True"),
        new=C("base64.b64encode(data, wrapcol=64)", "wrapcol", None,
              [r"\bwrapcol\s*="], r"wrapcol", KW("base64", "b64encode", "wrapcol")),
    ),
    notes="Detection keys on the wrapping (as stage-6 b64_wrapcol): base64.b64encode stays on the injected line. "
          "current: a range(0, len(s), n) chunking loop or comprehension, or textwrap.wrap / fill. new: wrapcol= "
          "(b64encode only has it). alt: encodebytes, a bare wrap / fill, slicing b64 in 64-character steps by "
          "other means. The injection puts the unwrapped body into the PEM (the res line changes because it "
          "joined the deleted lines list). The new-API fix wraps at 64 with wrapcol=64; b64encode(wrapcol=) "
          "inserts newlines between lines only, matching the upstream join. current exists_expr is True (a "
          "builtin idiom).",
)
