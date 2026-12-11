"""Trimmed VoiceStudio mini-repo (task voicestudio_dense_chars; see repos/voicestudio_dense_chars/SOURCE.md).

Deletions only. Kept unchanged: backend/core/__init__.py, backend/core/render_trace.py, backend/core/scrub.py,
backend/services/__init__.py, backend/services/chunked_tts.py, tests/test_chunked_tts_dense_script.py,
tests/test_no_unspeakable_chunks_1330.py. Trimmed by deleting lines: pyproject.toml (only the
[tool.pytest.ini_options] table), tests/conftest.py (only the imports and the sys.path set-up of lines 1-11),
tests/test_chunked_tts.py (without `import torch`, the concat tests and the endpoint tests, which need torch /
fastapi / the app).
Usage: python3 -I mk_voicestudio.py <clone at the pinned commit> <dest repo dir>
"""
import ast
import shutil
import sys
from pathlib import Path

up = Path(sys.argv[1])
dest = Path(sys.argv[2])
if dest.exists():
    shutil.rmtree(dest)


def w(rel, text):
    p = dest / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


for rel in ("backend/core/__init__.py", "backend/core/render_trace.py", "backend/core/scrub.py",
            "backend/services/__init__.py", "backend/services/chunked_tts.py",
            "tests/test_chunked_tts_dense_script.py", "tests/test_no_unspeakable_chunks_1330.py"):
    w(rel, (up / rel).read_text())

# pyproject.toml: the [tool.pytest.ini_options] table only
lines = (up / "pyproject.toml").read_text().split("\n")
a = lines.index("[tool.pytest.ini_options]")
b = next((i for i in range(a + 1, len(lines)) if lines[i].startswith("[")), len(lines))
while not lines[b - 1].strip():
    b -= 1
w("pyproject.toml", "\n".join(lines[a:b]) + "\n")

# tests/conftest.py: imports + sys.path insertion (lines 1-11)
cl = (up / "tests/conftest.py").read_text().split("\n")
assert cl[10].strip() == "sys.path.insert(0, _BACKEND)", cl[10]
w("tests/conftest.py", "\n".join(cl[:11]) + "\n")

# tests/test_chunked_tts.py: drop `import torch` and every test / helper that needs torch, fastapi or the app
src = (up / "tests/test_chunked_tts.py").read_text()
tl = src.split("\n")
tree = ast.parse(src)
keep_tests = {"test_short_text_is_single_chunk", "test_long_text_splits_at_sentence_boundaries",
              "test_abbreviations_do_not_split", "test_decimals_do_not_split", "test_bracket_tags_are_atomic",
              "test_clause_fallback_when_no_sentence_end", "test_hard_cut_when_no_boundaries",
              "test_zero_max_chars_disables_chunking", "test_empty_text",
              "test_urdu_paragraph_splits_only_at_full_stops", "test_urdu_full_stop_without_following_space",
              "test_devanagari_danda_is_a_sentence_end", "test_arabic_comma_is_a_clause_boundary",
              "test_dropped_chunk_log_scrubs_secrets_and_home_paths"}
kill = set()
for n in tree.body:
    if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name not in keep_tests:
        s = min([n.lineno] + [d.lineno for d in n.decorator_list])
        kill.update(range(s - 1, n.end_lineno))
    if isinstance(n, ast.Import) and [x.name for x in n.names] == ["torch"]:
        kill.add(n.lineno - 1)
out = [ln for i, ln in enumerate(tl) if i not in kill]
res = []
for ln in out:  # collapse runs of 3+ blank lines left by the removals
    if not ln.strip() and len(res) >= 2 and not res[-1].strip() and not res[-2].strip():
        continue
    res.append(ln)
w("tests/test_chunked_tts.py", "\n".join(res))
shutil.copy(up / "LICENSE", dest.parent / "LICENSE.upstream")
