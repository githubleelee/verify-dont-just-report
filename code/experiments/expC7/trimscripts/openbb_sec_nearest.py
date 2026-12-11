"""Trim openbq-org/OpenBB@f0f1852 (subproject openbb_platform/providers/sec) into repos/openbb_sec_nearest/repo
(UPSTREAM state; deletions only). The mini-repository root is openbb_platform/providers/sec (own pyproject.toml).

python3 -I experiments/expC7/trimscripts/openbb_sec_nearest.py <clone> <root LICENSE file> experiments/expC7/repos/openbb_sec_nearest/repo
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from trim import top_spans  # noqa: E402

up = Path(sys.argv[1]) / "openbb_platform/providers/sec"; lic = Path(sys.argv[2]); dest = Path(sys.argv[3])
if dest.exists():
    shutil.rmtree(dest)


def w(rel, text):
    (dest / rel).parent.mkdir(parents=True, exist_ok=True)
    (dest / rel).write_text(text)


pp = (up / "pyproject.toml").read_text()
i = pp.index("[tool.pytest.ini_options]")
w("pyproject.toml", pp[i:].split("\n\n")[0] + "\n")          # only the pytest table
w("openbb_sec/__init__.py", "")                               # emptied: registers every fetcher via openbb_core
for rel in ["openbb_sec/utils/__init__.py", "openbb_sec/utils/filing_sections.py", "tests/__init__.py"]:
    w(rel, (up / rel).read_text())
te = (up / "tests/test_filing_sections.py").read_text()
lines = te.split("\n")
gone = {lines.index("from bs4 import BeautifulSoup")}
if lines[gone.copy().pop() + 1] == "":
    gone.add(gone.copy().pop() + 1)
sp = top_spans(te)
for name in ["test_extract_section_html_titled_only", "test_extract_section_html_untitled_only",
             "test_extract_section_html_skips_long_and_crossref_elements", "test_extract_section_html_no_match",
             "test_extract_section_html_dedupes_nested_headers", "test_is_bold_paragraph_empty_and_span_weight",
             "test_split_bold_sections_splits_and_skips_containers"]:   # need bs4 (BeautifulSoup)
    a, b = sp[name]
    gone.update(range(a - 1, b))
    k = a - 2
    while k >= 0 and lines[k] == "":
        gone.add(k); k -= 1
w("tests/test_filing_sections.py", "\n".join(l for j, l in enumerate(lines) if j not in gone).rstrip("\n") + "\n")
shutil.copy(lic, dest.parent / "LICENSE.upstream")
