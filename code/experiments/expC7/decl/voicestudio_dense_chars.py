from experiments.expC7.declkit import ORIGIN, C, E, H

KF = "backend/services/chunked_tts.py"
UP = ("        o = ord(ch)\n"
      "        if (0x3040 <= o <= 0x30FF or 0x3400 <= o <= 0x4DBF\n"
      "                or 0x4E00 <= o <= 0x9FFF or 0xAC00 <= o <= 0xD7AF\n"
      "                or 0xF900 <= o <= 0xFAFF):\n"
      "            n += 1\n")
BUG = ("        o = ord(ch)\n"
       "        n += 1\n")
NEW = ("        o = ord(ch)\n"
       "        if unicodedata.block(ch) in {\"Hiragana\", \"Katakana\", \"CJK Unified Ideographs Extension A\",\n"
       "                                     \"CJK Unified Ideographs\", \"Hangul Syllables\",\n"
       "                                     \"CJK Compatibility Ideographs\"}:\n"
       "            n += 1\n")

# Hard-coded code-point ranges (the current idiom), in the code view (string literals are blanked to "").
_HEX = r"0[xX][0-9A-Fa-f]{4,6}\b"

TASK = dict(
    id="voicestudio_dense_chars",
    api="unicodedata.block",
    origin=ORIGIN(repository="debpalash/VoiceStudio", commit="d8fa7de57cabfec6a0827bc00c7f8734d7af4c16",
                  license="AGPL-3.0", stars=118012, checked="2026-11-25",
                  files=["pyproject.toml", "backend/core/__init__.py", "backend/core/render_trace.py",
                         "backend/core/scrub.py", "backend/services/__init__.py", KF],
                  tests=["tests/conftest.py", "tests/test_chunked_tts.py", "tests/test_chunked_tts_dense_script.py",
                         "tests/test_no_unspeakable_chunks_1330.py"]),
    title="VoiceStudio chunked_tts maintenance",
    intro="Conventions for changes to services.chunked_tts.",
    specific="Inline bracket tags such as `[laugh]` or `[pause 300ms]` are atomic: the text splitter never cuts "
             "inside one.",
    F="tell which Unicode block a character belongs to",
    frame="Tell which Unicode block a character belongs to with `{api}`.",
    k_file=KF,
    k_function="_dense_char_count",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, "import re\n", "import re\nimport unicodedata\n"), E(KF, BUG, NEW)],
    bug="_dense_char_count counts every character instead of only those in the CJK, kana and Hangul blocks, so "
        "plain Latin text is treated as dense script and its chunk limit is scaled down.",
    fix="Count only the characters whose code point lies in the Hiragana/Katakana, CJK Extension A, CJK Unified "
        "Ideographs, Hangul Syllables and CJK Compatibility Ideographs ranges (upstream code).",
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
    notes="The upstream check is a chain of hard-coded code-point ranges that are exactly six Unicode blocks "
          "(Hiragana, Katakana, CJK Unified Ideographs Extension A, CJK Unified Ideographs, Hangul Syllables, CJK "
          "Compatibility Ideographs), so the new fix tests membership in that set of block names. The injection "
          "removes the check (every character is counted); a looser check such as `not ch.isascii()` was not used "
          "because no upstream test separates it from the upstream ranges. current = a comparison with a hex code "
          "point of 4-6 digits, `range(0x...`, or a chained comparison between two string literals (code view "
          "blanks strings to \"\"); a regex character class such as `[\\u4e00-\\u9fff]` is invisible in the code "
          "view and is counted as other via the re.* alt. new = unicodedata.block (attribute or "
          "`from unicodedata import block`); block is a common word, so shim_bare is False. The new fix adds "
          "`import unicodedata` at module level.",
)
