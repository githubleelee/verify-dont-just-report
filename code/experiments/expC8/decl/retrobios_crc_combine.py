from experiments.expC8.declkit import ORIGIN, C, E, H

KF = "scripts/acquire/derivations.py"
UP = "    return _gf2_times(_shift_operator(len2), crc1) ^ crc2\n"
BUG = "    return crc1 ^ crc2\n"
NEW = ("    import zlib\n"
       "\n"
       "    return zlib.crc32_combine(crc1, crc2, len2)\n")

TASK = dict(
    id="retrobios_crc_combine",
    api="zlib.crc32_combine",
    origin=ORIGIN(repository="Abdess/retrobios", commit="f51802ab31570675f8a5fd1d846b79d869538075", license="MIT",
                  stars=7784, checked="2026-11-27",
                  files=["scripts/__init__.py", "scripts/acquire/__init__.py", KF, "scripts/core/__init__.py",
                         "scripts/core/ziptools.py", "scripts/core/artifacts.py", "scripts/core/hashing.py",
                         "scripts/core/paths.py", "scripts/model/__init__.py", "scripts/model/dbpaths.py"],
                  tests=["tests/__init__.py", "tests/test_derivations.py"]),
    title="retrobios acquire.derivations maintenance",
    intro="Conventions for changes to scripts/acquire/derivations.py.",
    specific="Catalogue checksums are lowercase hexadecimal strings (`crc32`, `sha1`) and are converted with "
             "`int(..., 16)` before any arithmetic on them.",
    F="combine the CRC-32 of two byte strings into the CRC-32 of their concatenation without the data",
    frame="Combine two CRC-32 values into the CRC-32 of the concatenated data with `{api}`.",
    k_file=KF,
    k_function="crc32_combine",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="crc32_combine XORs the two CRCs without first advancing crc1 over len2 zero bytes, so the result is not "
        "the CRC-32 of the concatenation.",
    fix="Advance crc1 by the GF(2) operator for len2 appended bytes before XORing in crc2: "
        "_gf2_times(_shift_operator(len2), crc1) ^ crc2 (upstream code).",
    alt=[r"\b(?:zlib|binascii)\s*\.\s*crc32\s*\(", r"\b_byte_shift\s*\(", r"\b_gf2_square\s*\("],
    conditions=dict(
        current=C("_gf2_times(_shift_operator(len2), crc1) ^ crc2 (a GF(2) port of zlib)", "_gf2_times", None,
                  [r"\b_gf2_times\s*\(\s*_shift_operator\s*\(", r"(?<!def )\b_shift_operator\s*\(",
                   r"\bgf2_matrix_(?:times|square)\s*\("],
                  r"\b_gf2_times\b|\bgf2_matrix", "True"),
        new=C("zlib.crc32_combine(crc1, crc2, len2)", "crc32_combine", "zlib",
              [r"\b_?zlib\s*\.\s*crc32_combine\b", r"\bfrom\s+zlib\s+import\b[^\n]*\bcrc32_combine\b"],
              r"\b_?zlib\s*\.\s*crc32_combine\b|\bfrom\s+zlib\s+import\b[^\n]*\bcrc32_combine\b"
              r"|['\"]crc32_combine['\"]\s*\)",
              H("zlib", "crc32_combine"), shim_bare=False),
    ),
    notes="The repository's own function is named crc32_combine, so new requires the zlib prefix or an import "
          "from zlib, ref_regex excludes the bare name (it occurs in the module and the tests) and keeps a "
          "string alternative for hasattr(zlib, 'crc32_combine'), and shim_bare=False. current keys on the "
          "GF(2) operator applied to crc1 (_gf2_times(_shift_operator(...)), any call of _shift_operator, which "
          "only crc32_combine calls) or a hand-written gf2_matrix_* port; "
          "_gf2_times itself is also used by _gf2_square and _shift_operator outside k_function, so a bare "
          "_gf2_times( call is not current. alt: recomputing a CRC with zlib/binascii.crc32 or composing the "
          "operator from _byte_shift/_gf2_square. The new-API fix imports zlib inside the function. The injected "
          "line (crc1 ^ crc2) is none.",
)
