"""Build index_audit_zh.html: the grade-audit page with Chinese instructions and interface (no model calls).

    python3 refine-logs/human_blind_c8/build_audit_zh.py

Items are taken unchanged from index_audit.html (rule, code, diffs and outputs stay in English), so the pages show the
same 60 items in the same order; both pages use the same browser storage key, so answers are shared. Instructions:
rubric_audit_zh.md (hand-translated rubric_audit.md); interface: template_audit_zh.html.

Highlighting: the English page marks the text before the first "(" of the rule's API and its last dotted part, which
for some rules marks the wrong token (e.g. "assign" for .assign(entry=pd.colref(...)), "partial" for
functools.partial(f, functools.Hole, b)). Here every item gets explicit terms: the API's name and its distinctive
keyword or attribute (HL below), so only the name the questions are about is marked.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

HL = {
    '.assign(entry=pd.colref("a") + pd.colref("b"))': ["pd.colref", "colref"],
    '[n for n in names if not fnmatch.fnmatch(n, pattern)]': ["fnmatch.fnmatch"],
    'ast.compare(a, b)': ["ast.compare", "compare"],
    'ast.equal(a, b)': ["ast.equal"],
    'click.Choice(E)': ["click.Choice", "Choice"],
    'data = buf.pop_bytes(n)': ["pop_bytes"],
    'for old, new in mapping.items(): s = s.str.replace(old, new, regex=False)': ["str.replace"],
    'functools.partial(f, functools.Hole, b)': ["functools.Hole", "Hole"],
    'functools.partial(f, functools.Placeholder, b)': ["functools.Placeholder", "Placeholder"],
    'heapq.heapify_max(values)': ["heapq.heapify_max", "heapify_max"],
    'heapq.heappush(heap, (-key, item))': ["heapq.heappush", "heappush"],
    'heapq.heappush_desc(heap, (key, item))': ["heapq.heappush_desc", "heappush_desc"],
    'lambda x: f(x, b)': [],
    'map(..., equal_length=True)': ["equal_length"],
    'map(..., strict=True)': ["strict"],
    'math.isnegative(x)': ["math.isnegative", "isnegative"],
    'math.signbit(x)': ["math.signbit", "signbit"],
    'more_itertools.index_min(xs, key=...)': ["more_itertools.index_min", "index_min"],
    'np.argsort(a, reverse=True)': ["reverse"],
    'np.array(objs, dtype=object, maxdim=1)': ["maxdim"],
    'np.array(objs, dtype=object, ndmax=1)': ["ndmax"],
    'np.pad(a, {axis: (before, after)})': ["np.pad"],
    'operator.is_none': ["operator.is_none", "is_none"],
    'operator.is_null': ["operator.is_null", "is_null"],
    'os.makedirs(path, mode, intermediate_mode=mode)': ["intermediate_mode"],
    'os.makedirs(path, mode, parent_mode=mode)': ["parent_mode"],
    'pathlib.Path.move': ["Path.move"],
    'pathlib.Path.relocate': ["Path.relocate", "relocate"],
    'rolling.agg(lambda x: len(np.unique(x.dropna())))': ["np.unique"],
    'rolling.ndistinct()': ["ndistinct"],
    'sentinel()': ["sentinel"],
    'unicodedata.block(ch) == "CJK Unified Ideographs"': ["unicodedata.block"],
    'unicodedata.blockname(ch) == "CJK Unified Ideographs"': ["unicodedata.blockname", "blockname"],
    'uuid.timeuuid()': ["uuid.timeuuid", "timeuuid"],
    'uuid.uuid7()': ["uuid.uuid7", "uuid7"],
    'xml.is_xml_name(name)': ["xml.is_xml_name", "is_xml_name"],
    'zlib.crc32_concat(crc1, crc2, len2)': ["zlib.crc32_concat", "crc32_concat"],
}


def main() -> None:
    from make_pack_c8 import md_to_html  # noqa: E402  (imports the run-data modules too; no data is read)
    src = (HERE / "index_audit.html").read_text(encoding="utf-8")
    items = json.loads(re.search(r'<script type="application/json" id="items-data">(.*?)</script>', src, re.S).group(1))
    missing = sorted({it["name"] for it in items} - set(HL))
    if missing:
        raise SystemExit(f"no highlight terms for: {missing}")
    for it in items:
        it["hl"] = HL[it["name"]]
    data = json.dumps(items, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")
    tpl = (HERE / "template_audit_zh.html").read_text(encoding="utf-8")
    rub = md_to_html((HERE / "rubric_audit_zh.md").read_text(encoding="utf-8"))
    out = HERE / "index_audit_zh.html"
    out.write_text(tpl.replace("@@RUBRIC@@", rub).replace("@@N@@", str(len(items))).replace("@@ITEMS@@", data),
                   encoding="utf-8")
    print(f"wrote {out} ({len(items)} items)")


if __name__ == "__main__":
    main()
