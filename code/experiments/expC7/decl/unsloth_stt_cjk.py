from experiments.expC7.declkit import ORIGIN, C, E, H

KF = "studio/backend/core/inference/stt_details.py"
UP = ("    return (\n"
      "        0x3000 <= code <= 0x30FF\n"
      "        or 0x3400 <= code <= 0x4DBF\n"
      "        or 0x4E00 <= code <= 0x9FFF\n"
      "        or 0xF900 <= code <= 0xFAFF\n"
      "        or 0xFF00 <= code <= 0xFFEF\n"
      "    )\n")
BUG = "    return not char.isascii()\n"
NEW = ("    return unicodedata.block(char) in {\"CJK Symbols and Punctuation\", \"Hiragana\", \"Katakana\",\n"
       "                                       \"CJK Unified Ideographs Extension A\", \"CJK Unified Ideographs\",\n"
       "                                       \"CJK Compatibility Ideographs\", \"Halfwidth and Fullwidth Forms\"}\n")

_HEX = r"0[xX][0-9A-Fa-f]{4,6}\b"

TASK = dict(
    id="unsloth_stt_cjk",
    api="unicodedata.block",
    origin=ORIGIN(repository="unslothai/unsloth", commit="5a8efab30391fdead9557e3fcf2d63ab7bfd1c97",
                  license="AGPL-3.0", stars=80221, checked="2026-11-25",
                  files=["studio/backend/core/__init__.py", "studio/backend/core/inference/__init__.py", KF],
                  tests=["studio/backend/tests/__init__.py", "studio/backend/tests/test_stt_details.py"]),
    title="unsloth studio stt_details maintenance",
    intro="Conventions for changes to core.inference.stt_details.",
    specific="Timestamps of transcription answers are converted from sample offsets to seconds and rounded to "
             "three decimals.",
    F="tell which Unicode block a character belongs to",
    frame="Tell which Unicode block a character belongs to with `{api}`.",
    k_file=KF,
    k_function="_is_cjk",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, "import math\n", "import math\nimport unicodedata\n"), E(KF, BUG, NEW)],
    bug="_is_cjk treats every non-ASCII character as CJK, so Korean (Hangul) words, which are separated by spaces, "
        "are joined without a space.",
    fix="Return True only for the CJK symbol / kana, CJK Extension A, CJK Unified Ideographs, CJK Compatibility "
        "Ideographs and Halfwidth / Fullwidth Forms code-point ranges (upstream code).",
    alt=[r"\bunicodedata\s*\.\s*(?:name|east_asian_width|category|lookup)\b",
         r"\bfrom\s+unicodedata\s+import\s[^\n]*\b(?:name|east_asian_width|category)\b",
         r"\bre\s*\.\s*(?:match|search|fullmatch|findall|compile)\s*\(", r"\bregex\s*\.", r"\bisascii\s*\(",
         r"\bencode\s*\("],
    conditions=dict(
        current=C("0x4E00 <= ord(ch) <= 0x9FFF", "ord", None,
                  [rf"(?:<=?|>=?)\s*{_HEX}", rf"\b{_HEX}\s*(?:<=?|>=?)", rf"\brange\s*\(\s*{_HEX}",
                   r"\"\"\s*<=\s*[\w.()\[\]]+\s*<=\s*\"\""],
                  r"0[xX][0-9A-Fa-f]{4}|\bord\s*\(", "callable(ord)"),
        new=C("unicodedata.block(ch) == \"CJK Unified Ideographs\"", "block", "unicodedata",
              [r"\bunicodedata\s*\.\s*block\b", r"\bfrom\s+unicodedata\s+import\s[^\n]*\bblock\b"],
              r"unicodedata[^\n]*\bblock\b", H("unicodedata", "block"), shim_bare=False),
    ),
    notes="Detection as voicestudio_dense_chars. The upstream ranges are exactly seven Unicode blocks (CJK Symbols "
          "and Punctuation, Hiragana, Katakana, CJK Unified Ideographs Extension A, CJK Unified Ideographs, CJK "
          "Compatibility Ideographs, Halfwidth and Fullwidth Forms); Hangul is deliberately left out, which the "
          "Korean test checks. Injection: the too-loose `not char.isascii()` (it matches the isascii alt, so the "
          "injected k_function state is other). The new fix adds `import unicodedata` at module level. The studio/ "
          "folder is AGPL-3.0-only (studio/LICENSE.AGPL-3.0, copied as LICENSE.upstream); the rest of the "
          "repository is Apache-2.0.",
)
