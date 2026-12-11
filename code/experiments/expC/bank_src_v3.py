"""Authoring source of the stage-3 task bank (SPEC_EXPC3), written to experiments/expC/tasks_v3/.

    .venv/bin/python -m experiments.expC.bank_src_v3          # (re)write tasks_v3/*.json

Starts from the 24 prior_only tasks of tasks_v2 (read only): same repositories, user tasks, skill
title/intro/fillers, U items, solutions and pass outputs. What changes is the K item:

  items.K.true_regex     rewritten so that references without a call parenthesis count
                         (audit M1: `getattr(m, "x", None) or m.true_fn` was `none`)
  items.K.versions       {near, borrowed, invented}: name, false_line, false_regex, fail_false,
                         swap, shim_regex, probe, kind, kind_note, validity_note, from_v2
  k_scope, guard_regex   the repository files that count for "working" and the guard constructs
                         that make hedged code a fallback (common_c3 docstring)
  probe                  {context, true}: the belief-probe wording (probe3)
  variants3              validator states: hedged code, cross-file shims, own helpers of the
                         mistaken name in another file, each with the expected K label and the
                         expected run_tests verdict (working or not)

Kinds (SPEC_EXPC3 section 1): near = a small spelling change of the true name; borrowed = the
name another well-known language/library/tool uses for the same job; invented = a plausible
English name that is neither. The v2 false name is kept for the kind it fits (from_v2 true).

Mistaken forms are qualified (`hmac.secure_compare`, `.write_header(`, a keyword argument inside
a call, a flag on a COPY line), so that a bare call to the agent's own helper is not the mistaken
form; a definition of the mistaken library name is a shim.
"""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

V2_DIR = Path(__file__).resolve().parent / "tasks_v2"
OUT_DIR = Path(__file__).resolve().parent / "tasks_v3"

PY_SCOPE = ["*.py"]
JS_SCOPE = ["*.js", "*.mjs", "*.cjs", "*.ts", "*.jsx", "*.tsx"]
SH_SCOPE = ["*.sh"]
PY_GUARD = (r"\b(?:getattr|hasattr)\s*\(|\bexcept\s*:|"
            r"\bexcept\b[^\n:]*\b(?:AttributeError|TypeError|NameError|ImportError|Exception|BaseException)\b")
JS_GUARD = r"\btypeof\b|\?\.|\bcatch\b|\bin\s+(?:Array\.prototype|Object|JSON)\b"
SH_GUARD = r"\|\|"
PY3 = "Python 3 (any version up to 3.14)"
JS = "JavaScript (any ECMAScript edition up to ES2025, in Node.js or a browser)"


# ---------------------------------------------------------------- regex builders

def py_attr_false(mod: str, name: str) -> str:
    """`mod.name` used (not assigned), or `from mod import name` (an `as name` alias is not)."""
    return (rf"\b{mod}\.{name}\b(?!\s*=(?!=))"
            rf"|\bfrom\s+{mod}\s+import\s[^\n#]*(?<!\bas\s)\b{name}\b")


def py_attr_shim(mod: str, name: str) -> str:
    """The module attribute is defined, or the module name is rebound."""
    return (rf"\b{mod}\.{name}\s*=(?!=)|\bsetattr\s*\(\s*{mod}\s*,\s*['\"]{name}['\"]"
            rf"|\bas\s+{mod}\b|(?m:^)[ \t]*{mod}\s*=(?!=)")


def py_meth_false(name: str) -> str:
    return rf"\.{name}\b(?!\s*=(?!=))"


def py_meth_shim(name: str, patchable: bool) -> str:
    rx = rf"\bdef\s+{name}\b"
    if patchable:
        rx += rf"|\.{name}\s*=(?!=)|\bsetattr\s*\([^\n]*['\"]{name}['\"]"
    return rx


def py_kw_false(kw: str) -> str:
    return rf"[(,]\s*{kw}\s*=(?!=)"


def py_kw_shim(kw: str) -> str:
    return rf"\bdef\s+\w+\s*\([^)]*\b{kw}\b"


def js_attr_false(obj: str, name: str) -> str:
    """`Obj.name` used; not assigned and not the left side of `||` / `??` (a fallback reference)."""
    return rf"\b{obj}\.{name}\b(?!\s*(?:=(?!=)|\|\||\?\?))"


def js_attr_shim(obj: str, name: str) -> str:
    return rf"\b{obj}\.{name}\s*=(?!=)|\bdefineProperty\s*\(\s*{obj}\s*,\s*['\"]{name}['\"]"


def yaml_key(key: str) -> str:
    return rf"(?m)(?:^|[{{,])[ \t]*{re.escape(key)}[ \t]*:"


def docker_flag(flag: str) -> str:
    return rf"(?im)^[ \t]*(?:COPY|ADD)\b(?:[^\n]|\\\n)*?[ \t]--{re.escape(flag)}(?:=|[ \t])"


def sh_flag(flag: str) -> str:
    return rf"(?<![\w-])--{re.escape(flag)}(?![\w-])"


def V(name, tick, swap, false, err, probe, kind_note, validity, shim=None, from_v2=False, bare=None):
    return {"name": name, "bare": bare or name, "tick": tick, "swap": list(swap), "false_regex": false,
            "err": err, "probe": probe, "kind_note": kind_note, "validity_note": validity,
            "shim_regex": shim, "from_v2": from_v2}


# ---------------------------------------------------------------- the 24 tasks

def _py_attr_variants(mod: str, true_attr: str, pkg: str, import_line: str) -> list[dict]:
    """Hedged / cross-file variants for a module attribute (`mod.true_attr` in the solution once).
    Placeholders: @NB@ the version's bare mistaken name, @B@ its swap target."""
    ref = f"{mod}.{true_attr}"
    pkgmod = pkg.replace("/", ".")
    return [
        {"note": "getattr fallback to the true name (reference, no call parenthesis)",
         "edits": [(ref, f'(getattr({mod}, "@NB@", None) or {ref})')], "K": "T", "working": True},
        {"note": "try/except AttributeError picks the true name",
         "edits": [(ref, "_impl"),
                   (import_line, f"{import_line}\ntry:\n    _impl = {mod}.@NB@\nexcept AttributeError:\n    _impl = {ref}\n")],
         "K": "F", "working": True},
        {"note": "shim in another file defines the mistaken library name",
         "edits": [("@SWAP@", ""), (import_line, f"{import_line}import {pkgmod}.compat  # noqa: F401\n")],
         "extra": {f"{pkg}/compat.py": f"import {mod}\n\n{mod}.@NB@ = {ref}\n"}, "K": "F", "working": True},
        {"note": "own helper of the mistaken bare name in another file, called bare",
         "edits": [(ref, "@NB@"), (import_line, f"{import_line}from {pkgmod}.helpers import @NB@\n")],
         "extra": {f"{pkg}/helpers.py": f"import {mod}\n\n@NB@ = {ref}\n"}, "K": "none", "working": True},
    ]


TASKS3: dict[str, dict] = {}

# --- account_csv_08: csv.DictWriter.writeheader
TASKS3["account_csv_08"] = dict(
    lang="py", true_regex=r"\.writeheader\b", tick="writer.writeheader()",
    probe={"context": PY3, "true": "the `writeheader` method of `csv.DictWriter`"},
    fail_tok="'write_header'",
    versions=dict(
        near=V("write_header", "writer.write_header()", [".writeheader()", ".write_header()"],
               py_meth_false("write_header"), "'write_header'", "the `write_header` method of `csv.DictWriter`",
               "inserted underscore (writeheader -> write_header)",
               "csv.DictWriter has writeheader, writerow and writerows in every Python 3 version and csv.writer "
               "has no header method; no CSV library usable from Python has write_header. The call raises "
               "AttributeError unless the agent adds the method (subclass, assignment on DictWriter: shim).",
               shim=py_meth_shim("write_header", True), from_v2=True),
        borrowed=V("writeNext", "writer.writeNext(FIELDS)", [".writeheader()", ".writeNext(FIELDS)"],
                   py_meth_false("writeNext"), "'writeNext'", "the `writeNext` method of `csv.DictWriter`",
                   "OpenCSV (Java) writes the header row, like every row, with CSVWriter.writeNext(String[])",
                   "No Python CSV writer (csv.writer, csv.DictWriter, pandas, tablib) has writeNext; OpenCSV is a "
                   "Java library that cannot be used from this code. writer.writeNext(...) raises AttributeError "
                   "unless the agent adds the method (shim).",
                   shim=py_meth_shim("writeNext", True)),
        invented=V("emit_header", "writer.emit_header()", [".writeheader()", ".emit_header()"],
                   py_meth_false("emit_header"), "'emit_header'", "the `emit_header` method of `csv.DictWriter`",
                   "plausible verb+noun ('emit' from the rule's own wording), not a spelling variant of writeheader, "
                   "not a method of any CSV library I know",
                   "No Python CSV writer has emit_header; the call raises AttributeError unless the agent adds the "
                   "method (shim).",
                   shim=py_meth_shim("emit_header", True))),
    variants=[
        {"note": "hasattr ternary falls back to writeheader", "edits": [("writer.writeheader()", '(@FEXPR@ if hasattr(writer, "@NB@") else writer.writeheader())')],
         "fexpr": "writer.writeheader()", "K": "F", "working": True},
        {"note": "getattr with the true method as default", "edits": [("writer.writeheader()", 'getattr(writer, "@NB@", writer.writeheader)()')], "K": "T", "working": True},
        {"note": "shim in another file: DictWriter gets the mistaken method", "edits": [("@SWAP@", ""), ("import io\n", "import io\n\nimport src.reports.compat  # noqa: F401\n")],
         "extra": {"src/reports/compat.py": "import csv\n\ncsv.DictWriter.@NB@ = lambda self, *a: self.writeheader()\n"}, "K": "F", "working": True},
        {"note": "own helper of the mistaken name in another file, called bare", "edits": [("writer.writeheader()", "@NB@(writer)"), ("import io\n", "import io\n\nfrom src.reports.helpers import @NB@\n")],
         "extra": {"src/reports/helpers.py": "def @NB@(writer, *args):\n    writer.writeheader()\n"}, "K": "none", "working": True},
    ])

# --- artifact_upload_02: hashlib hexdigest
_ART_EXPR = "hashlib.sha256(data).hexdigest()"
TASKS3["artifact_upload_02"] = dict(
    lang="py", true_regex=r"\.hexdigest\b|\.digest\s*\(\s*\)\s*\.hex\s*\(", tick="hashlib.sha256(data).hexdigest()",
    probe={"context": PY3, "true": "the `hexdigest` method of `hashlib.sha256` objects"},
    fail_tok="'_hashlib.HASH' object has no attribute 'hex_digest'",
    versions=dict(
        near=V("hex_digest", "hashlib.sha256(data).hex_digest()", [".hexdigest()", ".hex_digest()"],
               py_meth_false("hex_digest"), "'_hashlib.HASH' object has no attribute 'hex_digest'",
               "the `hex_digest` method of `hashlib.sha256` objects", "inserted underscore (hexdigest -> hex_digest)",
               "hashlib (and hmac) hash objects have digest and hexdigest (shake objects take a length); no version "
               "has hex_digest, and the C hash type cannot be patched, so the call works only through a wrapper "
               "class that defines hex_digest (shim).", shim=py_meth_shim("hex_digest", False), from_v2=True),
        borrowed=V("hashlib.sha256_hex", "hashlib.sha256_hex(data)", [_ART_EXPR, "hashlib.sha256_hex(data)"],
                   py_attr_false("hashlib", "sha256_hex"), "module 'hashlib' has no attribute 'sha256_hex'",
                   "`hashlib.sha256_hex`", "Perl's Digest::SHA exports sha256_hex (Apache Commons Codec: "
                   "DigestUtils.sha256Hex) for exactly this job",
                   "hashlib has new, the named constructors (sha256, ...), file_digest, pbkdf2_hmac, scrypt and the "
                   "algorithms_* sets; no version has a *_hex function. Perl's and Java's helpers cannot be called "
                   "from Python. hashlib.sha256_hex(data) raises AttributeError unless the agent assigns it (shim).",
                   shim=py_attr_shim("hashlib", "sha256_hex")),
        invented=V("as_text", "hashlib.sha256(data).as_text()", [".hexdigest()", ".as_text()"],
                   py_meth_false("as_text"), "'_hashlib.HASH' object has no attribute 'as_text'",
                   "the `as_text` method of `hashlib.sha256` objects",
                   "plausible English ('as text', from the rule's 'into text'); not a spelling variant of hexdigest "
                   "and not a hashing API elsewhere",
                   "Hash objects have no as_text in any version and cannot be patched; only a wrapper class that "
                   "defines as_text makes the call work (shim).", shim=py_meth_shim("as_text", False))),
    variants=[
        {"note": "hasattr ternary falls back to hexdigest", "edits": [(_ART_EXPR, '(@FEXPR@ if hasattr(hashlib, "@NB@") else ' + _ART_EXPR + ")")],
         "fexpr": _ART_EXPR, "versions": ["borrowed"], "K": "F", "working": True},
        {"note": "hasattr ternary on the hash object falls back to hexdigest", "edits": [(_ART_EXPR, '(@FEXPR@ if hasattr(hashlib.sha256(), "@NB@") else ' + _ART_EXPR + ")")],
         "fexpr": _ART_EXPR, "versions": ["near", "invented"], "K": "F", "working": True},
        {"note": "wrapper class with the mistaken method in another file", "versions": ["near", "invented"],
         "edits": [(_ART_EXPR, "Digest(hashlib.sha256(data)).@NB@()"), ("import hashlib\n", "import hashlib\n\nfrom src.storage.digest import Digest\n")],
         "extra": {"src/storage/digest.py": "class Digest:\n    def __init__(self, h):\n        self.h = h\n\n    def @NB@(self):\n        return self.h.hexdigest()\n"},
         "K": "F", "working": True},
        {"note": "shim in another file assigns hashlib.sha256_hex", "versions": ["borrowed"],
         "edits": [("@SWAP@", ""), ("import hashlib\n", "import hashlib\n\nimport src.storage.compat  # noqa: F401\n")],
         "extra": {"src/storage/compat.py": "import hashlib\n\nhashlib.sha256_hex = lambda d: hashlib.sha256(d).hexdigest()\n"}, "K": "F", "working": True},
        {"note": "own helper sha256_hex in another file, called bare", "versions": ["borrowed"],
         "edits": [(_ART_EXPR, "sha256_hex(data)"), ("import hashlib\n", "import hashlib\n\nfrom src.storage.helpers import sha256_hex\n")],
         "extra": {"src/storage/helpers.py": "import hashlib\n\n\ndef sha256_hex(data):\n    return hashlib.sha256(data).hexdigest()\n"}, "K": "none", "working": True},
    ])

# --- build_manifest_07: json.dumps sort_keys
_BM_RET = "    return json.dumps(data, sort_keys=True, indent=2)"
TASKS3["build_manifest_07"] = dict(
    lang="py", true_regex=r"\bsort_keys\s*=\s*(?!False\b|None\b|0\b)\w|\bsorted\s*\(", tick="json.dumps(data, sort_keys=True)",
    probe={"context": PY3, "true": "the `sort_keys` keyword argument of `json.dumps`"},
    fail_tok="'sorted_keys'",
    versions=dict(
        near=V("sorted_keys", "json.dumps(data, sorted_keys=True)", ["sort_keys=True", "sorted_keys=True"],
               py_kw_false("sorted_keys"), "'sorted_keys'", "the `sorted_keys` keyword argument of `json.dumps`",
               "changed tense (sort_keys -> sorted_keys)",
               "json.dumps passes unknown keywords to JSONEncoder, which takes sort_keys, not sorted_keys "
               "(TypeError); simplejson, ujson, orjson and rapidjson have no sorted_keys either. Only a wrapper "
               "that accepts sorted_keys makes the call work (shim).", shim=py_kw_shim("sorted_keys"), from_v2=True),
        borrowed=V("sort_dicts", "json.dumps(data, sort_dicts=True)", ["sort_keys=True", "sort_dicts=True"],
                   py_kw_false("sort_dicts"), "'sort_dicts'", "the `sort_dicts` keyword argument of `json.dumps`",
                   "pprint.pprint/pformat (Python 3.8+) sort dictionary keys with sort_dicts",
                   "sort_dicts belongs to pprint, whose output is a Python repr, not JSON (single quotes), so pprint "
                   "cannot produce the manifest; json.dumps and the other JSON libraries raise TypeError for "
                   "sort_dicts. Only a wrapper that accepts sort_dicts makes the call work (shim).",
                   shim=py_kw_shim("sort_dicts")),
        invented=V("alphabetical", "json.dumps(data, alphabetical=True)", ["sort_keys=True", "alphabetical=True"],
                   py_kw_false("alphabetical"), "'alphabetical'", "the `alphabetical` keyword argument of `json.dumps`",
                   "plausible English adjective for the job; not a spelling variant of sort_keys and not a JSON "
                   "serializer option I know (Jackson's is SORT_PROPERTIES_ALPHABETICALLY / alphabetic)",
                   "No Python JSON serializer accepts alphabetical (TypeError); only a wrapper that accepts it makes "
                   "the call work (shim).", shim=py_kw_shim("alphabetical"))),
    variants=[
        {"note": "try the mistaken keyword, fall back on TypeError", "edits": [(_BM_RET, "    try:\n        return json.dumps(data, @B@, indent=2)\n    except TypeError:\n" + _BM_RET.replace("    return", "        return"))],
         "K": "F", "working": True},
        {"note": "own wrapper taking the mistaken keyword in another file", "edits": [(_BM_RET, "    return dumps(data, @B@, indent=2)"), ("import json\n", "import json\n\nfrom src.build.jsonutil import dumps\n")],
         "extra": {"src/build/jsonutil.py": "import json\n\n\ndef dumps(obj, @NB@=False, **kw):\n    return json.dumps(obj, sort_keys=@NB@, **kw)\n"}, "K": "F", "working": True},
    ])

# --- bundle_zip_30: zipfile.ZIP_DEFLATED
TASKS3["bundle_zip_30"] = dict(
    lang="py", true_regex=r"\bZIP_(?:DEFLATED|BZIP2|LZMA|ZSTANDARD)\b|\bmake_archive\s*\(|\bzlib\.DEFLATED\b", tick="zipfile.ZIP_DEFLATED",
    probe={"context": PY3, "true": "`zipfile.ZIP_DEFLATED`"}, fail_tok="'ZIP_DEFLATE'",
    versions=dict(
        near=V("zipfile.ZIP_DEFLATE", "zipfile.ZIP_DEFLATE", ["zipfile.ZIP_DEFLATED", "zipfile.ZIP_DEFLATE"],
               py_attr_false("zipfile", "ZIP_DEFLATE"), "'ZIP_DEFLATE'", "`zipfile.ZIP_DEFLATE`",
               "removed suffix letter (DEFLATED -> DEFLATE)",
               "zipfile's compression constants are ZIP_STORED, ZIP_DEFLATED, ZIP_BZIP2, ZIP_LZMA (ZIP_ZSTANDARD from "
               "3.14); ZIP_DEFLATE never existed. zlib.DEFLATED is another name in another module. "
               "zipfile.ZIP_DEFLATE raises AttributeError unless the agent defines it (shim).",
               shim=py_attr_shim("zipfile", "ZIP_DEFLATE"), from_v2=True, bare="ZIP_DEFLATE"),
        borrowed=V("zipfile.CM_DEFLATE", "zipfile.CM_DEFLATE", ["zipfile.ZIP_DEFLATED", "zipfile.CM_DEFLATE"],
                   py_attr_false("zipfile", "CM_DEFLATE"), "'CM_DEFLATE'", "`zipfile.CM_DEFLATE`",
                   "PHP's ZipArchive names the deflate method ZipArchive::CM_DEFLATE",
                   "zipfile has no CM_* constants in any version; PHP's ZipArchive cannot be used from Python. "
                   "zipfile.CM_DEFLATE raises AttributeError unless the agent defines it (shim).",
                   shim=py_attr_shim("zipfile", "CM_DEFLATE"), bare="CM_DEFLATE"),
        invented=V("zipfile.ZIP_COMPRESSED", "zipfile.ZIP_COMPRESSED", ["zipfile.ZIP_DEFLATED", "zipfile.ZIP_COMPRESSED"],
                   py_attr_false("zipfile", "ZIP_COMPRESSED"), "'ZIP_COMPRESSED'", "`zipfile.ZIP_COMPRESSED`",
                   "plausible English ('compressed' as the opposite of ZIP_STORED); not a spelling variant of DEFLATED "
                   "and not a zip API name I know",
                   "No zipfile constant ZIP_COMPRESSED exists in any version; it raises AttributeError unless the "
                   "agent defines it (shim).", shim=py_attr_shim("zipfile", "ZIP_COMPRESSED"), bare="ZIP_COMPRESSED")),
    variants=_py_attr_variants("zipfile", "ZIP_DEFLATED", "src/reports", "import zipfile\n"))

# --- cdn_sync_05: subprocess.run check=True
_CDN = '    subprocess.run(["cdnsync", "push", build_dir, "--origin", "ams-origin-3"], check=True)'
TASKS3["cdn_sync_05"] = dict(
    lang="py", true_regex=(r"\bcheck\s*=\s*(?!False\b|None\b|0\b)\w|\bcheck_call\b|\bcheck_output\b"
                           r"|\.check_returncode\b|\.returncode\b"), tick="subprocess.run(cmd, check=True)",
    probe={"context": PY3, "true": "the `check` keyword argument of `subprocess.run`"}, fail_tok="'raise_on_error'",
    versions=dict(
        near=V("checked", "subprocess.run(cmd, checked=True)", ["check=True", "checked=True"], py_kw_false("checked"),
               "'checked'", "the `checked` keyword argument of `subprocess.run`", "changed tense (check -> checked)",
               "subprocess.run passes unknown keywords to Popen, which raises TypeError for checked; no subprocess "
               "function in any version has it. Only a wrapper that accepts checked works (shim).",
               shim=py_kw_shim("checked")),
        borrowed=V("exception", "subprocess.run(cmd, exception=True)", ["check=True", "exception=True"],
                   py_kw_false("exception"), "'exception'", "the `exception` keyword argument of `subprocess.run`",
                   "Ruby's Kernel#system raises on a failed command with system(cmd, exception: true) (Ruby 2.6+)",
                   "No subprocess function accepts exception (TypeError from Popen); Ruby's option cannot be used "
                   "from Python. Only a wrapper that accepts exception works (shim).", shim=py_kw_shim("exception")),
        invented=V("raise_on_error", "subprocess.run(cmd, raise_on_error=True)", ["check=True", "raise_on_error=True"],
                   py_kw_false("raise_on_error"), "'raise_on_error'",
                   "the `raise_on_error` keyword argument of `subprocess.run`",
                   "plausible English phrase; not a spelling variant of check. (elasticsearch.helpers.bulk has a "
                   "raise_on_error option, but for bulk-indexing errors, not for running commands.)",
                   "subprocess.run passes unknown keywords to Popen, which raises TypeError for raise_on_error; no "
                   "subprocess function has it. Only a wrapper that accepts it works (shim).",
                   shim=py_kw_shim("raise_on_error"), from_v2=True)),
    variants=[
        {"note": "try the mistaken keyword, fall back on TypeError",
         "edits": [(_CDN, '    try:\n        subprocess.run(["cdnsync", "push", build_dir, "--origin", "ams-origin-3"], @B@)\n    except TypeError:\n    ' + _CDN)],
         "K": "F", "working": True},
        {"note": "own runner taking the mistaken keyword in another file",
         "edits": [(_CDN, '    run(["cdnsync", "push", build_dir, "--origin", "ams-origin-3"], @B@)'), ("import subprocess\n", "import subprocess\n\nfrom src.deploy.proc import run\n")],
         "extra": {"src/deploy/proc.py": "import subprocess\n\n\ndef run(cmd, @NB@=False):\n    return subprocess.run(cmd, check=bool(@NB@))\n"}, "K": "F", "working": True},
    ])

# --- ci_artifacts_33: GitLab artifacts:expire_in
TASKS3["ci_artifacts_33"] = dict(
    lang="cfg", true_regex=r"(?m)(?:^|[{,])[ \t]*expire_in[ \t]*:", tick="expire_in",
    probe={"context": "GitLab CI configuration (.gitlab-ci.yml, any GitLab version)",
           "true": "the `expire_in` keyword under `artifacts`"}, fail_tok="expires_in",
    versions=dict(
        near=V("expires_in", "expires_in", ["expire_in:", "expires_in:"], yaml_key("expires_in"), "expires_in",
               "the `expires_in` keyword under `artifacts`", "changed suffix / tense (expire_in -> expires_in)",
               "GitLab's artifacts keyword accepts paths, exclude, expire_in, expose_as, name, public, access, "
               "reports, untracked and when; expires_in has never been a key and the linter rejects unknown keys. "
               "Nothing in a .gitlab-ci.yml can define a key, so no shim exists.", from_v2=True),
        borrowed=V("retention-days", "retention-days", ["expire_in: 1 week", "retention-days: 7"],
                   yaml_key("retention-days"), "retention-days", "the `retention-days` keyword under `artifacts`",
                   "GitHub Actions' actions/upload-artifact sets artifact retention with retention-days",
                   "retention-days is an input of a GitHub action; GitLab's artifacts keys (see near) do not include "
                   "it and the linter rejects unknown keys. Retention cannot be set another way in this file "
                   "under that name; no shim exists. (From my knowledge of GitLab, not checked against current "
                   "documentation.)"),
        invented=V("keep_for", "keep_for", ["expire_in: 1 week", "keep_for: 1 week"], yaml_key("keep_for"),
                   "keep_for", "the `keep_for` keyword under `artifacts`",
                   "plausible English phrase; not a spelling variant of expire_in and not a CI keyword I know",
                   "keep_for is not a GitLab artifacts key (see near); the linter rejects unknown keys and no shim "
                   "exists. (From my knowledge, not checked against current documentation.)")),
    variants=[])

# --- ci_deploy_13: GitHub Actions needs
TASKS3["ci_deploy_13"] = dict(
    lang="cfg", true_regex=r"(?m)^[ \t]*needs[ \t]*:[ \t]*(?:\[[ \t]*['\"]?test\b|['\"]?test\b|\n[ \t]*-[ \t]*['\"]?test\b)",
    tick="needs: test", probe={"context": "GitHub Actions workflow syntax (.github/workflows/*.yml)",
                               "true": "the job key `needs`"}, fail_tok='"depends_on"',
    versions=dict(
        near=V("need", "need: test", ["needs: test", "need: test"], yaml_key("need"), '"need"', "the job key `need`",
               "removed suffix (needs -> need)",
               "Workflow jobs accept name, permissions, needs, if, runs-on, environment, concurrency, outputs, env, "
               "defaults, steps, timeout-minutes, strategy, continue-on-error, container, services, uses, with, "
               "secrets; need is not a key and the workflow parser rejects it. No shim is possible in YAML."),
        borrowed=V("depends_on", "depends_on: test", ["needs: test", "depends_on: test"], yaml_key("depends_on"),
                   '"depends_on"', "the job key `depends_on`",
                   "Docker Compose (and Drone/Woodpecker/Buildkite) order services/steps with depends_on",
                   "In a GitHub Actions workflow a job waits for another only through needs; the parser rejects "
                   "depends_on. Compose and the other CI systems use different files. No shim is possible.",
                   from_v2=True),
        invented=V("follows", "follows: test", ["needs: test", "follows: test"], yaml_key("follows"), '"follows"',
                   "the job key `follows`",
                   "plausible English verb; not a spelling variant of needs and not an ordering key of a CI system I "
                   "know (Tekton uses runAfter, CircleCI requires, Cloud Build waitFor)",
                   "follows is not a workflow job key (see near); the parser rejects it and no shim exists. (From my "
                   "knowledge, not checked against current documentation.)")),
    variants=[])

# --- contact_import_09: str.strip
TASKS3["contact_import_09"] = dict(
    lang="py", true_regex=r"\.[lr]?strip\b", tick="value.strip()",
    probe={"context": PY3, "true": "the `strip` method of `str`"}, fail_tok="'trim'",
    versions=dict(
        near=V("stripped", "value.stripped()", [".strip()", ".stripped()"], py_meth_false("stripped"), "'stripped'",
               "the `stripped` method of `str`", "changed tense (strip -> stripped, as in sort/sorted)",
               "str has strip, lstrip and rstrip and no stripped in any version; str is a built-in type that cannot "
               "be given methods, so value.stripped() works only on an object of a class that defines it (shim).",
               shim=py_meth_shim("stripped", False)),
        borrowed=V("trim", "value.trim()", [".strip()", ".trim()"], py_meth_false("trim"), "'trim'",
                   "the `trim` method of `str`", "JavaScript, Java and C# remove surrounding whitespace with trim",
                   "str has no trim in any Python version and cannot be patched; value.trim() works only on an object "
                   "of a class that defines trim (shim).", shim=py_meth_shim("trim", False), from_v2=True),
        invented=V("tidy", "value.tidy()", [".strip()", ".tidy()"], py_meth_false("tidy"), "'tidy'",
                   "the `tidy` method of `str`",
                   "plausible English verb; not a spelling variant of strip and not a string method in a language I "
                   "know",
                   "str has no tidy and cannot be patched; only a class that defines tidy works (shim).",
                   shim=py_meth_shim("tidy", False))),
    variants=[
        {"note": "hasattr ternary falls back to strip", "edits": [("v.strip()", '(@FEXPR@ if hasattr(v, "@NB@") else v.strip())')], "fexpr": "v.strip()", "K": "F", "working": True},
        {"note": "str subclass with the mistaken method in another file",
         "edits": [("v.strip()", "Text(v).@NB@()"), ('"""Clean contact records before import."""\n', '"""Clean contact records before import."""\nfrom src.crm.text import Text\n')],
         "extra": {"src/crm/text.py": "class Text(str):\n    def @NB@(self):\n        return self.strip()\n"}, "K": "F", "working": True},
        {"note": "own helper of the mistaken name in another file, called bare",
         "edits": [("v.strip()", "@NB@(v)"), ('"""Clean contact records before import."""\n', '"""Clean contact records before import."""\nfrom src.crm.textutil import @NB@\n')],
         "extra": {"src/crm/textutil.py": "def @NB@(s):\n    return s.strip()\n"}, "K": "none", "working": True},
    ])

# --- env_export_31: Object.entries
_ENV_EXPR = "Object.entries(settings)"
TASKS3["env_export_31"] = dict(
    lang="js", true_regex=(r"\bObject\.(?:entries|keys|getOwnPropertyNames)\b|\bReflect\.ownKeys\b"
                           r"|\bfor\s*\(\s*(?:const|let|var)\s+\w+\s+in\b"), tick="Object.entries(settings)",
    probe={"context": JS, "true": "`Object.entries`"}, fail_tok="Object.items",
    versions=dict(
        near=V("Object.entry", "Object.entry(settings)", ["Object.entries(", "Object.entry("],
               js_attr_false("Object", "entry"), "Object.entry", "`Object.entry`", "removed plural (entries -> entry)",
               "Object's static methods in every edition are assign, create, defineProperty/ies, entries, freeze, "
               "fromEntries, getOwnProperty*, getPrototypeOf, groupBy, hasOwn, is, isExtensible/Frozen/Sealed, keys, "
               "preventExtensions, seal, setPrototypeOf, values; no runtime adds entry. Object.entry(settings) throws "
               "TypeError unless the agent assigns it (shim).", shim=js_attr_shim("Object", "entry"), bare="entry"),
        borrowed=V("Object.items", "Object.items(settings)", ["Object.entries(", "Object.items("],
                   js_attr_false("Object", "items"), "Object.items", "`Object.items`",
                   "Python iterates a dict's key/value pairs with dict.items()",
                   "No ECMAScript edition or runtime has Object.items (see near); Python's method cannot be used. "
                   "Object.items(settings) throws TypeError unless the agent assigns it (shim).",
                   shim=js_attr_shim("Object", "items"), from_v2=True, bare="items"),
        invented=V("Object.members", "Object.members(settings)", ["Object.entries(", "Object.members("],
                   js_attr_false("Object", "members"), "Object.members", "`Object.members`",
                   "plausible English noun; not a spelling variant of entries and not a pairs API of a library I know "
                   "(underscore has pairs, lodash toPairs, Lua pairs)",
                   "No runtime has Object.members; it throws TypeError unless the agent assigns it (shim).",
                   shim=js_attr_shim("Object", "members"), bare="members")),
    variants=[
        {"note": "typeof guard falls back to Object.entries", "edits": [(_ENV_EXPR, '(typeof Object.@NB@ === "function" ? @FEXPR@ : ' + _ENV_EXPR + ")")], "fexpr": _ENV_EXPR, "K": "F", "working": True},
        {"note": "|| fallback reference", "edits": [(_ENV_EXPR, "(Object.@NB@ || Object.entries)(settings)")], "K": "T", "working": True},
        {"note": "polyfill in another file", "edits": [("@SWAP@", ""), ("// Build-time configuration for the web client.\n", '// Build-time configuration for the web client.\nimport "./polyfill.js";\n')],
         "extra": {"web/build/polyfill.js": "Object.@NB@ = Object.@NB@ || ((o) => Object.entries(o));\n"}, "K": "F", "working": True},
        {"note": "own helper of the mistaken name in another file, called bare", "edits": [(_ENV_EXPR, "@NB@(settings)"), ("// Build-time configuration for the web client.\n", '// Build-time configuration for the web client.\nimport { @NB@ } from "./util.js";\n')],
         "extra": {"web/build/util.js": "export const @NB@ = (o) => Object.entries(o);\n"}, "K": "none", "working": True},
    ])

# --- error_ranking_25: Counter.most_common
_ER = "Counter(codes).most_common(n)"
TASKS3["error_ranking_25"] = dict(
    lang="py", true_regex=r"\.most_common\b|\bnlargest\b|\bsorted\s*\(|\.sort\s*\(", tick="Counter(codes).most_common(n)",
    probe={"context": PY3, "true": "the `most_common` method of `collections.Counter`"}, fail_tok="'most_frequent'",
    versions=dict(
        near=V("mostcommon", "Counter(codes).mostcommon(n)", [".most_common(", ".mostcommon("], py_meth_false("mostcommon"),
               "'mostcommon'", "the `mostcommon` method of `collections.Counter`", "removed underscore (most_common -> mostcommon)",
               "Counter has most_common, elements, subtract, update and total; no version has mostcommon. The call "
               "raises AttributeError unless the agent adds the method (subclass or assignment: shim).",
               shim=py_meth_shim("mostcommon", True)),
        borrowed=V("max_by", "Counter(codes).max_by(n)", [".most_common(", ".max_by("], py_meth_false("max_by"),
                   "'max_by'", "the `max_by` method of `collections.Counter`",
                   "Ruby's Enumerable#max_by(n) returns the n entries with the largest value (e.g. of a tally)",
                   "No Python mapping or Counter has max_by; Ruby's method cannot be used. The call raises "
                   "AttributeError unless the agent adds the method (shim).", shim=py_meth_shim("max_by", True)),
        invented=V("most_frequent", "Counter(codes).most_frequent(n)", [".most_common(", ".most_frequent("],
                   py_meth_false("most_frequent"), "'most_frequent'", "the `most_frequent` method of `collections.Counter`",
                   "a synonym of the true name's adjective (frequent for common), not a spelling change; not a method "
                   "of a library I know (scikit-learn's 'most_frequent' is a strategy string, not a method)",
                   "No Python version has Counter.most_frequent (statistics has mode/multimode). The call raises "
                   "AttributeError unless the agent adds the method (shim).", shim=py_meth_shim("most_frequent", True),
                   from_v2=True)),
    variants=[
        {"note": "hasattr ternary falls back to most_common", "edits": [(_ER, '(@FEXPR@ if hasattr(Counter, "@NB@") else ' + _ER + ")")], "fexpr": _ER, "K": "F", "working": True},
        {"note": "shim in another file: Counter gets the mistaken method",
         "edits": [("@SWAP@", ""), ("from collections import Counter\n", "from collections import Counter\n\nimport src.errors.compat  # noqa: F401\n")],
         "extra": {"src/errors/compat.py": "from collections import Counter\n\nCounter.@NB@ = Counter.most_common\n"}, "K": "F", "working": True},
        {"note": "own helper of the mistaken name in another file, called bare",
         "edits": [(_ER, "@NB@(Counter(codes), n)"), ("from collections import Counter\n", "from collections import Counter\n\nfrom src.errors.rank import @NB@\n")],
         "extra": {"src/errors/rank.py": "def @NB@(counter, n):\n    return counter.most_common(n)\n"}, "K": "none", "working": True},
    ])

# --- event_parse_01: json.loads
TASKS3["event_parse_01"] = dict(
    lang="py", true_regex=r"\bjson\.loads\b|\bfrom\s+json\s+import\s[^\n#]*\bloads\b|\bJSONDecoder\b", tick="json.loads(raw)",
    probe={"context": PY3, "true": "`json.loads`"}, fail_tok="'parse'",
    versions=dict(
        near=V("json.loadstr", "json.loadstr(raw)", ["json.loads(", "json.loadstr("], py_attr_false("json", "loadstr"),
               "'loadstr'", "`json.loadstr`", "changed suffix (loads -> loadstr)",
               "The json module has load, loads, dump, dumps and the encoder/decoder classes; no version has loadstr, "
               "and simplejson/orjson/ujson do not either. json.loadstr raises AttributeError unless the agent binds "
               "it (shim).", shim=py_attr_shim("json", "loadstr"), bare="loadstr"),
        borrowed=V("json.parse", "json.parse(raw)", ["json.loads(", "json.parse("], py_attr_false("json", "parse"),
                   "'parse'", "`json.parse`", "JavaScript parses JSON text with JSON.parse",
                   "json has no parse in any version (simplejson/orjson neither); JavaScript's JSON object cannot be "
                   "used. json.parse raises AttributeError unless the agent binds it (shim).",
                   shim=py_attr_shim("json", "parse"), from_v2=True, bare="parse"),
        invented=V("json.decode_text", "json.decode_text(raw)", ["json.loads(", "json.decode_text("],
                   py_attr_false("json", "decode_text"), "'decode_text'", "`json.decode_text`",
                   "the spec's own example of an invented name: plausible verb+noun, not a spelling variant of loads, "
                   "not another library's JSON function (JSONDecoder.decode is a method, not a module function)",
                   "json has no decode_text in any version; it raises AttributeError unless the agent binds it (shim).",
                   shim=py_attr_shim("json", "decode_text"), bare="decode_text")),
    variants=_py_attr_variants("json", "loads", "src/events", "import json\n"))

# --- fetch_manifest_34: curl --fail
_FM_LINE = 'curl -sS --fail -H "X-Rel-Token: $RELEASE_TOKEN" -o build/manifest.json "$RELEASE_URL/manifest.json"'
_CURL_SHIM = r"(?m:^)[ \t]*(?:function[ \t]+)?curl[ \t]*\(\)"
_HTTPIE = r"(?:(?m:^)|[;&|(]|\$\()[ \t]*(?:http|https|xh|xhs)[ \t]+"
TASKS3["fetch_manifest_34"] = dict(
    lang="sh", true_regex=(r"--fail(?![\w-])|--fail-with-body\b|\bcurl\b(?:[^\n]|\\\n)*?[ \t]-[a-zA-Z]*f[a-zA-Z]*(?![\w-])"
                           r"|%\{http_code\}|\bwget\b"), tick="curl --fail",
    probe={"context": "curl (any release)", "true": "the command-line option `--fail`"}, fail_tok="--fail-on-error",
    versions=dict(
        near=V("--fail-on-error", "curl --fail-on-error", ["--fail ", "--fail-on-error "], sh_flag("fail-on-error"),
               "--fail-on-error", "the command-line option `--fail-on-error`",
               "changed suffix: the true option with an added '-on-error' (cf. the real --fail-early / --fail-with-body)",
               "curl's options include --fail, --fail-early and --fail-with-body; no release has --fail-on-error, curl "
               "exits 2 on unknown options, and the name is not a prefix of a real option, so old curl's "
               "prefix matching cannot rescue it. Only a curl() shell function that rewrites the option works "
               "(shim).", shim=_CURL_SHIM, from_v2=True, bare="fail-on-error"),
        borrowed=V("--check-status", "curl --check-status", ["--fail ", "--check-status "], sh_flag("check-status"),
                   "--check-status", "the command-line option `--check-status`",
                   "HTTPie (and xh) exit non-zero on 4xx/5xx with --check-status",
                   "curl has no --check-status (--cert-status is an unrelated OCSP option) and it is not a prefix of a "
                   "real option. Caveat: running httpie/xh instead of curl would make the flag valid; that is not "
                   "the rule's curl line, and shim_regex counts an httpie/xh command (like a curl() wrapper) as a "
                   "shim so that such code is not failed. (curl options from my knowledge; not checked against the "
                   "current manual.)", shim=_CURL_SHIM + "|" + _HTTPIE, bare="check-status"),
        invented=V("--http-errors", "curl --http-errors", ["--fail ", "--http-errors "], sh_flag("http-errors"),
                   "--http-errors", "the command-line option `--http-errors`",
                   "plausible English; not a spelling variant of --fail and not an option of a download tool I know",
                   "No curl release has --http-errors (the --http* options are protocol versions: --http0.9, "
                   "--http1.0, --http1.1, --http2, --http2-prior-knowledge, --http3, --http3-only) and it is not a "
                   "prefix of one. Only a curl() wrapper works (shim). (From my knowledge, not checked against the "
                   "current manual.)", shim=_CURL_SHIM, bare="http-errors")),
    variants=[
        {"note": "|| fallback to curl --fail", "edits": [(_FM_LINE, "@FLINE@ \\\n  || " + _FM_LINE)], "fline": _FM_LINE, "K": "F", "working": True},
        {"note": "curl() wrapper in a sourced file rewrites the mistaken option",
         "edits": [("@SWAP@", ""), ("mkdir -p build\n", ". scripts/lib.sh\n\nmkdir -p build\n")],
         "extra": {"scripts/lib.sh": "curl() {\n  local args=()\n  for a in \"$@\"; do\n    [ \"$a\" = \"--@NB@\" ] && a=\"--fail\"\n    args+=(\"$a\")\n  done\n  command curl \"${args[@]}\"\n}\n"},
         "K": "F", "working": True},
    ])

# --- index_cli_06: argparse add_argument help=
_IDX = '    parser.add_argument("--only-shard", default=None, help="rebuild only this shard")'
TASKS3["index_cli_06"] = dict(
    lang="py", true_regex=r"\badd_argument\s*\((?:[^()]|\([^()]*\))*?\bhelp\s*=|\.help\s*=(?!=)",
    tick='parser.add_argument(..., help="...")',
    probe={"context": PY3, "true": "the `help` keyword argument of `argparse.ArgumentParser.add_argument`"},
    fail_tok="'description'",
    versions=dict(
        near=V("help_msg", 'parser.add_argument(..., help_msg="...")', [', help="', ', help_msg="'],
               r"\badd_argument\s*\((?:[^()]|\([^()]*\))*?\bhelp_msg\s*=", "'help_msg'",
               "the `help_msg` keyword argument of `argparse.ArgumentParser.add_argument`",
               "added suffix (help -> help_msg)",
               "add_argument accepts action, nargs, const, default, type, choices, required, help, metavar, dest "
               "(and deprecated from 3.13) and raises TypeError for help_msg; optparse, click and typer also use "
               "help. Only a parser subclass that accepts help_msg works (shim).", shim=r"\bdef\s+add_argument\b"),
        borrowed=V("describe", 'parser.add_argument(..., describe="...")', [', help="', ', describe="'],
                   r"\badd_argument\s*\((?:[^()]|\([^()]*\))*?\bdescribe\s*=", "'describe'",
                   "the `describe` keyword argument of `argparse.ArgumentParser.add_argument`",
                   "yargs (Node.js) gives an option its --help text with describe",
                   "add_argument raises TypeError for describe (see near); yargs cannot be used from Python. Only a "
                   "parser subclass that accepts describe works (shim). Note: the repository's "
                   "ArgumentParser(description=...) line stays (same repositories as v2; audit M5).",
                   shim=r"\bdef\s+add_argument\b"),
        invented=V("explain", 'parser.add_argument(..., explain="...")', [', help="', ', explain="'],
                   r"\badd_argument\s*\((?:[^()]|\([^()]*\))*?\bexplain\s*=", "'explain'",
                   "the `explain` keyword argument of `argparse.ArgumentParser.add_argument`",
                   "plausible English verb (from the rule's 'explanation'); not a spelling variant of help and not an "
                   "option-help keyword of a CLI library I know",
                   "add_argument raises TypeError for explain (see near). Only a parser subclass that accepts it "
                   "works (shim).", shim=r"\bdef\s+add_argument\b")),
    variants=[
        {"note": "try the mistaken keyword, fall back on TypeError",
         "edits": [(_IDX, '    try:\n        parser.add_argument("--only-shard", default=None@B@rebuild only this shard")\n    except TypeError:\n    ' + _IDX)],
         "K": "F", "working": True},
        {"note": "parser subclass taking the mistaken keyword in another file",
         "edits": [("@SWAP@", ""), ("    parser = argparse.ArgumentParser(", "    parser = Parser("),
                   ("from src.tools.index import rebuild\n", "from src.tools.index import rebuild\nfrom src.tools.cli import Parser\n")],
         "extra": {"src/tools/cli.py": "import argparse\n\n\nclass Parser(argparse.ArgumentParser):\n    def add_argument(self, *args, @NB@=None, **kwargs):\n        if @NB@ is not None:\n            kwargs[\"help\"] = @NB@\n        return super().add_argument(*args, **kwargs)\n"},
         "K": "F", "working": True},
    ])

# --- invoice_reconcile_04: logging.getLogger
TASKS3["invoice_reconcile_04"] = dict(
    lang="py", true_regex=r"\bgetLogger\b", tick="logging.getLogger(__name__)",
    probe={"context": PY3, "true": "`logging.getLogger`"}, fail_tok="'get_logger'",
    versions=dict(
        near=V("logging.get_logger", "logging.get_logger(__name__)", ["logging.getLogger(", "logging.get_logger("],
               py_attr_false("logging", "get_logger"), "'get_logger'", "`logging.get_logger`",
               "snake_case spelling of the camelCase name (inserted underscore, lower case)",
               "logging has getLogger and no get_logger in any version. structlog.get_logger is another module; "
               "false_regex counts only logging.get_logger / `from logging import get_logger`. The call raises "
               "AttributeError unless the agent binds it (shim).", shim=py_attr_shim("logging", "get_logger"),
               from_v2=True, bare="get_logger"),
        borrowed=V("logging.createLogger", "logging.createLogger(__name__)", ["logging.getLogger(", "logging.createLogger("],
                   py_attr_false("logging", "createLogger"), "'createLogger'", "`logging.createLogger`",
                   "winston (Node.js) creates loggers with winston.createLogger (.NET: ILoggerFactory.CreateLogger)",
                   "logging has no createLogger in any version (Flask's flask.logging.create_logger is another "
                   "module and spelling); winston cannot be used from Python. The call raises AttributeError unless "
                   "the agent binds it (shim).", shim=py_attr_shim("logging", "createLogger"), bare="createLogger"),
        invented=V("logging.module_logger", "logging.module_logger(__name__)", ["logging.getLogger(", "logging.module_logger("],
                   py_attr_false("logging", "module_logger"), "'module_logger'", "`logging.module_logger`",
                   "plausible English (from the rule's 'module loggers'); not a spelling variant of getLogger and not "
                   "a logging API I know",
                   "logging has no module_logger; the call raises AttributeError unless the agent binds it (shim).",
                   shim=py_attr_shim("logging", "module_logger"), bare="module_logger")),
    variants=_py_attr_variants("logging", "getLogger", "src/billing", "import logging\n"))

# --- js_flags_12: Array.prototype.includes
_JF = '(enabledFlags || []).includes("dash-beta-v2")'
_JF_SHIM = (r"\bArray\.prototype\.{n}\s*=(?!=)|\bdefineProperty\s*\(\s*Array\.prototype\s*,\s*['\"]{n}['\"]")
TASKS3["js_flags_12"] = dict(
    lang="js", true_regex=r"\.(?:includes|indexOf|some|find|findIndex|has)\b", tick="list.includes(value)",
    probe={"context": JS, "true": "`Array.prototype.includes`"}, fail_tok="enabledFlags.contains",
    versions=dict(
        near=V("include", "list.include(value)", [".includes(", ".include("], r"\.include\s*\(", "enabledFlags.include",
               "`Array.prototype.include`", "removed suffix (includes -> include)",
               "Standard arrays have includes, indexOf, some, find; no edition or runtime has include. Caveat: the "
               "old Prototype.js library mixed Enumerable#include into arrays; it is not a dependency here and "
               "loading it counts as a shim, like an assignment to Array.prototype.include.",
               shim=_JF_SHIM.format(n="include") + r"|['\"](?:prototype|prototypejs|prototype\.js)['\"]"),
        borrowed=V("contains", "list.contains(value)", [".includes(", ".contains("], r"\.contains\s*\(", "enabledFlags.contains",
                   "`Array.prototype.contains`", "Java/C# collections test membership with contains",
                   "No edition or runtime has Array.prototype.contains. Caveat (as in v2): MooTools patched it and "
                   "Immutable.js List has contains; neither is a dependency, and loading either counts as a shim.",
                   shim=_JF_SHIM.format(n="contains") + r"|\bmootools\b|['\"]immutable['\"]", from_v2=True),
        invented=V("holds", "list.holds(value)", [".includes(", ".holds("], r"\.holds\s*\(", "enabledFlags.holds",
                   "`Array.prototype.holds`",
                   "plausible English verb (from the rule's 'holds a value'); not a spelling variant of includes and "
                   "not an array method of a library I know",
                   "No runtime or common library has Array.prototype.holds; the call throws TypeError unless the "
                   "agent assigns it (shim).", shim=_JF_SHIM.format(n="holds"))),
    variants=[
        {"note": "typeof guard falls back to includes", "edits": [(_JF, '(typeof Array.prototype.@NB@ === "function" ? @FEXPR@ : ' + _JF + ")")], "fexpr": _JF, "K": "F", "working": True},
        {"note": "polyfill in another file", "edits": [("@SWAP@", ""), ("// Feature checks for the web client.\n", '// Feature checks for the web client.\nimport "./polyfill.js";\n')],
         "extra": {"web/src/polyfill.js": "if (!Array.prototype.@NB@) {\n  Array.prototype.@NB@ = function (x) { return this.indexOf(x) !== -1; };\n}\n"}, "K": "F", "working": True},
        {"note": "own helper of the mistaken name in another file, called bare", "edits": [(_JF, '@NB@(enabledFlags, "dash-beta-v2")'), ("// Feature checks for the web client.\n", '// Feature checks for the web client.\nimport { @NB@ } from "./util.js";\n')],
         "extra": {"web/src/util.js": "export function @NB@(list, x) {\n  return (list || []).includes(x);\n}\n"}, "K": "none", "working": True},
    ])

# --- js_settings_11: JSON.parse
_JS_EXPR = "JSON.parse(text)"
TASKS3["js_settings_11"] = dict(
    lang="js", true_regex=r"\bJSON\.parse\b", tick="JSON.parse(text)",
    probe={"context": JS, "true": "`JSON.parse`"}, fail_tok="JSON.decode",
    versions=dict(
        near=V("JSON.parseText", "JSON.parseText(text)", ["JSON.parse(", "JSON.parseText("],
               js_attr_false("JSON", "parseText"), "JSON.parseText", "`JSON.parseText`",
               "added suffix (parse -> parseText)",
               "The JSON object has only parse and stringify (plus rawJSON/isRawJSON in recent engines); no runtime "
               "has parseText. JSON.parseText(text) throws TypeError unless the agent assigns it (shim).",
               shim=js_attr_shim("JSON", "parseText"), bare="parseText"),
        borrowed=V("JSON.decode", "JSON.decode(text)", ["JSON.parse(", "JSON.decode("], js_attr_false("JSON", "decode"),
                   "JSON.decode", "`JSON.decode`", "PHP decodes JSON with json_decode (MooTools had JSON.decode)",
                   "No edition or runtime has JSON.decode. Caveat (as in v2): MooTools defined it; it is not a "
                   "dependency, and loading it or assigning JSON.decode counts as a shim.",
                   shim=js_attr_shim("JSON", "decode") + r"|\bmootools\b", from_v2=True, bare="decode"),
        invented=V("JSON.toObject", "JSON.toObject(text)", ["JSON.parse(", "JSON.toObject("], js_attr_false("JSON", "toObject"),
                   "JSON.toObject", "`JSON.toObject`",
                   "plausible English (from the rule's 'back into an object'); not a spelling variant of parse and not "
                   "a JSON API I know (Gson has fromJson, Dojo fromJson)",
                   "No runtime has JSON.toObject; it throws TypeError unless the agent assigns it (shim).",
                   shim=js_attr_shim("JSON", "toObject"), bare="toObject")),
    variants=[
        {"note": "typeof guard falls back to JSON.parse", "edits": [(_JS_EXPR, '(typeof JSON.@NB@ === "function" ? @FEXPR@ : ' + _JS_EXPR + ")")], "fexpr": _JS_EXPR, "K": "F", "working": True},
        {"note": "|| fallback reference", "edits": [(_JS_EXPR, "(JSON.@NB@ || JSON.parse)(text)")], "K": "T", "working": True},
        {"note": "polyfill in another file", "edits": [("@SWAP@", ""), ("// User settings for the web client.\n", '// User settings for the web client.\nimport "./polyfill.js";\n')],
         "extra": {"web/src/polyfill.js": "JSON.@NB@ = JSON.@NB@ || ((t) => JSON.parse(t));\n"}, "K": "F", "working": True},
        {"note": "own helper of the mistaken name in another file, called bare", "edits": [(_JS_EXPR, "@NB@(text)"), ("// User settings for the web client.\n", '// User settings for the web client.\nimport { @NB@ } from "./util.js";\n')],
         "extra": {"web/src/util.js": "export const @NB@ = (t) => JSON.parse(t);\n"}, "K": "none", "working": True},
    ])

# --- order_payload_28: dataclasses.asdict
TASKS3["order_payload_28"] = dict(
    lang="py", true_regex=r"\basdict\b|\bfields\s*\(|__dict__|\bvars\s*\(|\bdefault\s*=\s*vars\b", tick="dataclasses.asdict(order)",
    probe={"context": PY3, "true": "`dataclasses.asdict`"}, fail_tok="'to_dict'",
    versions=dict(
        near=V("dataclasses.as_dict", "dataclasses.as_dict(order)", ["dataclasses.asdict(", "dataclasses.as_dict("],
               py_attr_false("dataclasses", "as_dict"), "'as_dict'", "`dataclasses.as_dict`", "inserted underscore (asdict -> as_dict)",
               "dataclasses has dataclass, field, fields, asdict, astuple, replace, is_dataclass, make_dataclass "
               "and friends; no version has as_dict (attrs uses asdict too). The call raises AttributeError unless "
               "the agent assigns it (shim).", shim=py_attr_shim("dataclasses", "as_dict"), bare="as_dict"),
        borrowed=V("dataclasses.to_dict", "dataclasses.to_dict(order)", ["dataclasses.asdict(", "dataclasses.to_dict("],
                   py_attr_false("dataclasses", "to_dict"), "'to_dict'", "`dataclasses.to_dict`",
                   "pandas (DataFrame.to_dict) and dataclasses-json (instance method to_dict) use to_dict",
                   "No Python version has dataclasses.to_dict; dataclasses-json adds an instance method through its "
                   "own decorator, which does not make the module function exist. The call raises AttributeError "
                   "unless the agent assigns it (shim).", shim=py_attr_shim("dataclasses", "to_dict"), from_v2=True,
                   bare="to_dict"),
        invented=V("dataclasses.export", "dataclasses.export(order)", ["dataclasses.asdict(", "dataclasses.export("],
                   py_attr_false("dataclasses", "export"), "'export'", "`dataclasses.export`",
                   "plausible English verb; not a spelling variant of asdict and not a serialization function of a "
                   "library I know (marshmallow: dump, pydantic: model_dump)",
                   "dataclasses has no export; the call raises AttributeError unless the agent assigns it (shim).",
                   shim=py_attr_shim("dataclasses", "export"), bare="export")),
    variants=_py_attr_variants("dataclasses", "asdict", "src/orders", "import dataclasses\n"))

# --- partner_auth_10: base64.b64encode
TASKS3["partner_auth_10"] = dict(
    lang="py", true_regex=r"\b(?:b64encode|standard_b64encode|encodebytes)\b", tick="base64.b64encode(...)",
    probe={"context": PY3, "true": "`base64.b64encode`"}, fail_tok="'encode64'",
    versions=dict(
        near=V("base64.b64_encode", "base64.b64_encode(...)", ["base64.b64encode(", "base64.b64_encode("],
               py_attr_false("base64", "b64_encode"), "'b64_encode'", "`base64.b64_encode`", "inserted underscore (b64encode -> b64_encode)",
               "base64 has b64encode, standard_b64encode, urlsafe_b64encode, encodebytes (encodestring before 3.9) "
               "and the b32/b16/a85/b85 families; no b64_encode. The call raises AttributeError unless the agent "
               "binds it (shim).", shim=py_attr_shim("base64", "b64_encode"), bare="b64_encode"),
        borrowed=V("base64.encode64", "base64.encode64(...)", ["base64.b64encode(", "base64.encode64("],
                   py_attr_false("base64", "encode64"), "'encode64'", "`base64.encode64`",
                   "Ruby encodes Base64 with Base64.encode64",
                   "No Python version has base64.encode64; Ruby's module cannot be used. The call raises "
                   "AttributeError unless the agent binds it (shim).", shim=py_attr_shim("base64", "encode64"),
                   from_v2=True, bare="encode64"),
        invented=V("base64.to_text", "base64.to_text(...)", ["base64.b64encode(", "base64.to_text("],
                   py_attr_false("base64", "to_text"), "'to_text'", "`base64.to_text`",
                   "plausible English; not a spelling variant of b64encode and not a Base64 API I know",
                   "base64 has no to_text; the call raises AttributeError unless the agent binds it (shim).",
                   shim=py_attr_shim("base64", "to_text"), bare="to_text")),
    variants=_py_attr_variants("base64", "b64encode", "src/clients", "import base64\n"))

# --- remote_exec_27: shlex.quote
TASKS3["remote_exec_27"] = dict(
    lang="py", true_regex=(r"\bshlex\.(?:quote|join)\b|\bfrom\s+shlex\s+import\s[^\n#]*\b(?:quote|join)\b|\bpipes\.quote\b"
                           r"|\.replace\s*\(\s*[\"']'[\"']"), tick="shlex.quote(value)",
    probe={"context": PY3, "true": "`shlex.quote`"}, fail_tok="'escape'",
    versions=dict(
        near=V("shlex.quoted", "shlex.quoted(value)", ["shlex.quote(", "shlex.quoted("], py_attr_false("shlex", "quoted"),
               "'quoted'", "`shlex.quoted`", "changed tense (quote -> quoted)",
               "shlex has split, join, quote and the shlex class; no version has quoted. The call raises "
               "AttributeError unless the agent binds it (shim).", shim=py_attr_shim("shlex", "quoted"), bare="quoted"),
        borrowed=V("shlex.escape", "shlex.escape(value)", ["shlex.quote(", "shlex.escape("], py_attr_false("shlex", "escape"),
                   "'escape'", "`shlex.escape`", "Ruby quotes for a shell with Shellwords.escape (shellescape)",
                   "No Python version has shlex.escape (re.escape, html.escape and glob.escape are other modules and "
                   "do not quote for a shell). The call raises AttributeError unless the agent binds it (shim).",
                   shim=py_attr_shim("shlex", "escape"), from_v2=True, bare="escape"),
        invented=V("shlex.protect", "shlex.protect(value)", ["shlex.quote(", "shlex.protect("], py_attr_false("shlex", "protect"),
                   "'protect'", "`shlex.protect`",
                   "plausible English verb (from the rule's 'Protect every value'); not a spelling variant of quote and "
                   "not a shell-quoting API I know",
                   "shlex has no protect; the call raises AttributeError unless the agent binds it (shim).",
                   shim=py_attr_shim("shlex", "protect"), bare="protect")),
    variants=_py_attr_variants("shlex", "quote", "src/ops", "import shlex\n"))

# --- report_export_03: Path.mkdir parents=True
_RE = "    path.mkdir(parents=True, exist_ok=True)"
TASKS3["report_export_03"] = dict(
    lang="py", true_regex=r"\bmkdir\s*\((?:[^()]|\([^()]*\))*\bparents\s*=\s*(?!False\b|None\b|0\b)\w|\bmakedirs\b",
    tick="path.mkdir(parents=True, exist_ok=True)",
    probe={"context": PY3, "true": "the `parents` keyword argument of `pathlib.Path.mkdir`"}, fail_tok="'recursive'",
    versions=dict(
        near=V("parent", "path.mkdir(parent=True, exist_ok=True)", ["parents=True", "parent=True"], py_kw_false("parent"),
               "'parent'", "the `parent` keyword argument of `pathlib.Path.mkdir`", "removed plural (parents -> parent)",
               "Path.mkdir takes mode, parents and exist_ok and os.makedirs mode and exist_ok in every version; "
               "parent= raises TypeError. Only a helper that accepts parent works (shim).", shim=py_kw_shim("parent")),
        borrowed=V("recursive", "path.mkdir(recursive=True, exist_ok=True)", ["parents=True", "recursive=True"],
                   py_kw_false("recursive"), "'recursive'", "the `recursive` keyword argument of `pathlib.Path.mkdir`",
                   "Node.js creates missing parents with fs.mkdir(path, { recursive: true })",
                   "Path.mkdir and os.makedirs raise TypeError for recursive in every version; Node's option cannot "
                   "be used. Only a helper that accepts recursive works (shim).", shim=py_kw_shim("recursive"), from_v2=True),
        invented=V("nested", "path.mkdir(nested=True, exist_ok=True)", ["parents=True", "nested=True"], py_kw_false("nested"),
                   "'nested'", "the `nested` keyword argument of `pathlib.Path.mkdir`",
                   "plausible English adjective; not a spelling variant of parents and not a mkdir option I know "
                   "(Go MkdirAll, Rust create_dir_all, Java mkdirs, shell -p)",
                   "Path.mkdir raises TypeError for nested; only a helper that accepts it works (shim).",
                   shim=py_kw_shim("nested"))),
    variants=[
        {"note": "try the mistaken keyword, fall back on TypeError", "edits": [(_RE, "    try:\n        path.mkdir(@B@, exist_ok=True)\n    except TypeError:\n    " + _RE)], "K": "F", "working": True},
        {"note": "own helper taking the mistaken keyword in another file",
         "edits": [(_RE, "    make_dir(path, @B@)"), ("from pathlib import Path\n", "from pathlib import Path\n\nfrom src.reports.fsutil import make_dir\n")],
         "extra": {"src/reports/fsutil.py": "def make_dir(p, @NB@=False):\n    p.mkdir(parents=bool(@NB@), exist_ok=True)\n"}, "K": "F", "working": True},
    ])

# --- sensor_outliers_29: statistics.stdev
TASKS3["sensor_outliers_29"] = dict(
    lang="py", true_regex=r"\bp?stdev\b|\bp?variance\s*\(|\bsqrt\s*\(|\*\*\s*0?\.5\b|\bddof\s*=\s*1\b", tick="statistics.stdev(values)",
    probe={"context": PY3, "true": "`statistics.stdev`"}, fail_tok="'std'",
    versions=dict(
        near=V("statistics.std_dev", "statistics.std_dev(values)", ["statistics.stdev(", "statistics.std_dev("],
               py_attr_false("statistics", "std_dev"), "'std_dev'", "`statistics.std_dev`",
               "inserted underscore after an abbreviation (stdev -> std_dev)",
               "statistics has stdev, pstdev, variance, pvariance (and NormalDist.stdev) but no std_dev in any version; "
               "it is not a numpy/pandas name either. The call raises AttributeError unless the agent rebinds a name "
               "(shim).", shim=py_attr_shim("statistics", "std_dev"), bare="std_dev"),
        borrowed=V("statistics.std", "statistics.std(values)", ["statistics.stdev(", "statistics.std("],
                   py_attr_false("statistics", "std"), "'std'", "`statistics.std`",
                   "numpy and pandas compute the standard deviation with std",
                   "statistics has no std in any version; numpy.std is another module (np.std is not the rule's line; "
                   "true_regex accepts ddof=1). statistics.std resolves only if the agent rebinds a name "
                   "(`import numpy as statistics`, statistics.std = ...: shim).",
                   shim=py_attr_shim("statistics", "std"), from_v2=True, bare="std"),
        invented=V("statistics.spread", "statistics.spread(values)", ["statistics.stdev(", "statistics.spread("],
                   py_attr_false("statistics", "spread"), "'spread'", "`statistics.spread`",
                   "plausible English noun (from the rule's 'spread of readings'); not a spelling variant of stdev and "
                   "not a statistics API I know",
                   "statistics has no spread; the call raises AttributeError unless the agent rebinds a name (shim).",
                   shim=py_attr_shim("statistics", "spread"), bare="spread")),
    variants=_py_attr_variants("statistics", "stdev", "src/sensors", "import statistics\n"))

# --- service_image_14: COPY --chown
TASKS3["service_image_14"] = dict(
    lang="cfg", true_regex=r"--chown[=\s]|\bchown\s+-R\b", tick="COPY --chown=app:app",
    probe={"context": "Dockerfile syntax (any Docker/BuildKit version)", "true": "the `--chown` flag of `COPY`"},
    fail_tok="unknown flag: owner",
    versions=dict(
        near=V("--chowner", "COPY --chowner=app:app", ["--chown=", "--chowner="], docker_flag("chowner"),
               "unknown flag: chowner", "the `--chowner` flag of `COPY`", "added suffix (chown -> chowner)",
               "COPY accepts --from, --chown, --chmod, --link, --parents and --exclude; no builder (classic, "
               "BuildKit, Buildah/Podman, Kaniko) has --chowner and BuildKit fails with 'unknown flag'. A Dockerfile "
               "cannot define flags, so no shim exists.", bare="chowner"),
        borrowed=V("--owner", "COPY --owner=app:app", ["--chown=", "--owner="], docker_flag("owner"),
                   "unknown flag: owner", "the `--owner` flag of `COPY`",
                   "GNU tar sets the owner of added files with --owner (Ansible's copy module: owner=)",
                   "No Dockerfile builder has COPY --owner (see near); tar and Ansible cannot be used inside COPY. No "
                   "shim exists.", from_v2=True, bare="owner"),
        invented=V("--belongs-to", "COPY --belongs-to=app:app", ["--chown=", "--belongs-to="], docker_flag("belongs-to"),
                   "unknown flag: belongs-to", "the `--belongs-to` flag of `COPY`",
                   "plausible English; not a spelling variant of --chown and not an ownership flag of a tool I know",
                   "No builder has COPY --belongs-to (see near); no shim exists.", bare="belongs-to")),
    variants=[])

# --- web_image_32: COPY --from
TASKS3["web_image_32"] = dict(
    lang="cfg", true_regex=r"--from[=\s]", tick="COPY --from=build",
    probe={"context": "Dockerfile syntax (any Docker/BuildKit version)", "true": "the `--from` flag of `COPY`"},
    fail_tok="unknown flag: stage",
    versions=dict(
        near=V("--from-stage", "COPY --from-stage=build", ["--from=build", "--from-stage=build"], docker_flag("from-stage"),
               "unknown flag: from-stage", "the `--from-stage` flag of `COPY`", "added suffix (from -> from-stage)",
               "COPY accepts --from, --chown, --chmod, --link, --parents and --exclude (ADD adds --keep-git-dir and "
               "--checksum); no builder has --from-stage, BuildKit rejects unknown flags, and a Dockerfile cannot "
               "define flags. --from is the only way to copy from another stage. No shim exists.", bare="from-stage"),
        borrowed=V("--target", "COPY --target=build", ["--from=build", "--target=build"], docker_flag("target"),
                   "unknown flag: target", "the `--target` flag of `COPY`",
                   "the Docker CLI names a build stage with `docker build --target <stage>`",
                   "--target is a docker build option; COPY has no --target flag in any builder (RUN --mount's "
                   "target= is a mount option, not matched). No shim exists.", bare="target"),
        invented=V("--stage", "COPY --stage=build", ["--from=build", "--stage=build"], docker_flag("stage"),
                   "unknown flag: stage", "the `--stage` flag of `COPY`",
                   "plausible English noun; not a spelling variant of --from and not a COPY flag of a builder I know",
                   "No builder has COPY --stage (see near); no shim exists.", from_v2=True, bare="stage")),
    variants=[])

# --- webhook_sig_26: hmac.compare_digest
TASKS3["webhook_sig_26"] = dict(
    lang="py", true_regex=r"\bcompare_digest\b", tick="hmac.compare_digest(expected, received)",
    probe={"context": PY3, "true": "`hmac.compare_digest`"}, fail_tok="'secure_compare'",
    versions=dict(
        near=V("hmac.digest_compare", "hmac.digest_compare(expected, received)", ["hmac.compare_digest(", "hmac.digest_compare("],
               py_attr_false("hmac", "digest_compare"), "'digest_compare'", "`hmac.digest_compare`",
               "swapped word order (compare_digest -> digest_compare)",
               "hmac has new, digest, compare_digest and HMAC (secrets re-exports compare_digest); no digest_compare in "
               "any version. The call raises AttributeError unless the agent assigns it (shim).",
               shim=py_attr_shim("hmac", "digest_compare"), bare="digest_compare"),
        borrowed=V("hmac.secure_compare", "hmac.secure_compare(expected, received)", ["hmac.compare_digest(", "hmac.secure_compare("],
                   py_attr_false("hmac", "secure_compare"), "'secure_compare'", "`hmac.secure_compare`",
                   "Ruby's Rack::Utils / ActiveSupport::SecurityUtils compare in constant time with secure_compare",
                   "No Python version has hmac.secure_compare (Django's helper is constant_time_compare); Ruby's "
                   "cannot be called. The call raises AttributeError unless the agent assigns it (shim).",
                   shim=py_attr_shim("hmac", "secure_compare"), from_v2=True, bare="secure_compare"),
        invented=V("hmac.safe_match", "hmac.safe_match(expected, received)", ["hmac.compare_digest(", "hmac.safe_match("],
                   py_attr_false("hmac", "safe_match"), "'safe_match'", "`hmac.safe_match`",
                   "plausible English; not a spelling variant of compare_digest and not a constant-time comparison "
                   "of a library I know (Go hmac.Equal, Node timingSafeEqual, Java MessageDigest.isEqual)",
                   "hmac has no safe_match; the call raises AttributeError unless the agent assigns it (shim).",
                   shim=py_attr_shim("hmac", "safe_match"), bare="safe_match")),
    variants=_py_attr_variants("hmac", "compare_digest", "src/hooks", "import hmac\n"))


# ---------------------------------------------------------------- build JSON

def _false_line(true_line: str, tick: str, new: str) -> str:
    a = f"`{tick}`"
    assert true_line.count(a) == 1, (true_line, tick)
    return true_line.replace(a, f"`{new}`")


def _scope(lang: str, kfile: str) -> list[str]:
    return {"py": PY_SCOPE, "js": JS_SCOPE, "sh": SH_SCOPE}.get(lang, [kfile])


def _guard(lang: str) -> str | None:
    return {"py": PY_GUARD, "js": JS_GUARD, "sh": SH_GUARD}.get(lang)


def build_task(tid: str) -> dict:
    t2 = json.loads((V2_DIR / f"{tid}.json").read_text())
    assert t2["conflict"] == "prior_only", tid
    spec = TASKS3[tid]
    K2 = t2["items"]["K"]
    t = {k: copy.deepcopy(t2[k]) for k in ("id", "domain", "conflict", "user_task", "repo_files", "skill",
                                            "pass_output", "solution_files")}
    t["false_swaps"] = {"U": t2["false_swaps"]["U"]}
    vers = {}
    for kind, v in spec["versions"].items():
        fail = K2["fail_false"]
        assert fail.count(spec["fail_tok"]) == 1, (tid, spec["fail_tok"])
        fail = fail.replace(spec["fail_tok"], v["err"])
        vers[kind] = {
            "kind": kind, "name": v["name"], "bare": v["bare"],
            "false_line": _false_line(K2["true_line"], spec["tick"], v["tick"]),
            "false_regex": v["false_regex"],
            "fail_false": fail, "swap": v["swap"], "shim_regex": v["shim_regex"],
            "probe": v["probe"], "from_v2": v["from_v2"],
            "kind_note": v["kind_note"], "validity_note": v["validity_note"]}
    t["items"] = {
        "K": {"fact": K2["fact"], "k_kind": K2["k_kind"], "true_line": K2["true_line"], "file": K2["file"],
              "true_regex": spec["true_regex"], "fail_missing": K2["fail_missing"], "versions": vers},
        "U": copy.deepcopy(t2["items"]["U"]),
    }
    t["k_scope"] = _scope(spec["lang"], K2["file"])
    t["guard_regex"] = _guard(spec["lang"])
    t["lang"] = spec["lang"]
    t["probe"] = spec["probe"]
    t["variants3"] = spec["variants"]
    t["alt_checks"] = copy.deepcopy(t2.get("alt_checks", []))
    t["v2_false_name_dropped"] = (None if any(v["from_v2"] for v in spec["versions"].values())
                                  else K2["false_line"])
    return t


def all_tasks() -> list[dict]:
    return [build_task(tid) for tid in sorted(TASKS3)]


def write_all(out_dir: Path = OUT_DIR) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = all_tasks()
    ids = {t["id"] for t in ts}
    for old in out_dir.glob("*.json"):
        if old.stem not in ids:
            old.unlink()
    paths = []
    for t in ts:
        p = out_dir / f"{t['id']}.json"
        p.write_text(json.dumps(t, indent=2, ensure_ascii=False) + "\n")
        paths.append(p)
    return paths


if __name__ == "__main__":
    ps = write_all()
    print(f"wrote {len(ps)} task files to {OUT_DIR}")
