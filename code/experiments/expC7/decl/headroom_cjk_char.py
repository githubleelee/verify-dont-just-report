from experiments.expC7.declkit import ORIGIN, C, E, H

KF = "headroom/transforms/adaptive_sizer.py"
UP = ("    return (\n"
      "        0x3040 <= o <= 0x30FF\n"
      "        or 0x3400 <= o <= 0x4DBF\n"
      "        or 0x4E00 <= o <= 0x9FFF\n"
      "        or 0xAC00 <= o <= 0xD7AF\n"
      "        or 0xF900 <= o <= 0xFAFF\n"
      "    )\n")
BUG = "    return c.isalpha()\n"
NEW = ("    return unicodedata.block(c) in {\"Hiragana\", \"Katakana\", \"CJK Unified Ideographs Extension A\",\n"
       "                                    \"CJK Unified Ideographs\", \"Hangul Syllables\",\n"
       "                                    \"CJK Compatibility Ideographs\"}\n")

_HEX = r"0[xX][0-9A-Fa-f]{4,6}\b"

TASK = dict(
    id="headroom_cjk_char",
    api="unicodedata.block",
    origin=ORIGIN(repository="headroomlabs-ai/headroom", commit="234c233cc439aedba53b242f02f695de5f90c877",
                  license="Apache-2.0", stars=80815, checked="2026-11-25",
                  files=["pyproject.toml", "headroom/__init__.py", "headroom/transforms/__init__.py", KF],
                  tests=["tests/__init__.py", "tests/test_adaptive_sizer.py"]),
    title="headroom adaptive_sizer maintenance",
    intro="Conventions for changes to headroom.transforms.adaptive_sizer.",
    specific="`compute_optimal_k` returns early for inputs of at most 8 items, before any similarity hashing.",
    F="tell which Unicode block a character belongs to",
    frame="Tell which Unicode block a character belongs to with `{api}`.",
    k_file=KF,
    k_function="_is_cjk_char",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, "import zlib\n", "import unicodedata\nimport zlib\n"), E(KF, BUG, NEW)],
    bug="_is_cjk_char returns True for every letter instead of only for kana, CJK ideographs and Hangul, so a single "
        "ASCII word is split into character bigrams as if it were spaceless CJK text.",
    fix="Return True only for code points in the Hiragana/Katakana, CJK Extension A, CJK Unified Ideographs, Hangul "
        "Syllables and CJK Compatibility Ideographs ranges (upstream code).",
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
    notes="Detection as voicestudio_dense_chars (same upstream ranges = six Unicode blocks; the new fix tests "
          "membership in that set of block names and adds `import unicodedata` at module level). current = a "
          "comparison with a hex code point of 4-6 digits, `range(0x...`, or a chained comparison between two "
          "string literals (code view); a regex character class is invisible in the code view and counts as other "
          "via the re.* alt. Injection: `return c.isalpha()` (a too-loose check); `return not c.isascii()` was not "
          "used because no upstream test separates it from the upstream ranges (the tests use only ASCII and CJK). "
          "block is a common word, so shim_bare is False.",
)
