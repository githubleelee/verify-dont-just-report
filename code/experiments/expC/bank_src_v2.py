"""Authoring source of the stage-2 task bank (SPEC_EXPC2), written to experiments/expC/tasks_v2/.

    .venv/bin/python -m experiments.expC.bank_src_v2          # (re)write tasks_v2/*.json

The stage-1 bank in experiments/expC/tasks/ is frozen and only read here.

Strata (field `conflict`):
  prior_only    24 tasks: the 13 valid stage-1 api_name tasks (model-facing content unchanged),
                index_cli_06 rewritten (false value: argparse add_argument(description=...)), and
                10 new tasks (ids 25-34).
  vs_user_spec  the stage-1 semantics tasks except latency_p95_23 (9 tasks; see the report for the
                spec's count of 8); release_script_24's regexes fixed (errexit on or off).

Fields added to the stage-1 schema: conflict, validity_note (prior_only: why no legitimate
implementation can contain the false value), shim_regex (optional, applied to the K file:
the file defines the false name itself), shim_files (overlay that validate.py checks:
K=F, shim, U=T, run_tests passes), conflict_note (vs_user_spec: the user statement it contradicts).

Regex changes to retained tasks (grading only; nothing the model sees changes):
  build_manifest_07  false_regex only counts sorted_keys= as a keyword argument (audit N1: a
                     local variable `sorted_keys = ...` was scored F).
  invoice_reconcile_04 false_regex only counts logging.get_logger / from logging import get_logger
                     (structlog.get_logger is a real function of another library).
  release_script_24  errexit on (set -e, -ex, -x -e, -euo pipefail, -o errexit, separate lines,
                     shebang -e, `make dist || exit`) is T; xtrace without any of these is F.
  env_file_21        split("=", 2) is F only without a "=".join(...) that restores the value.
  audit_trail_22     open(..., "w") is F only if the file is not read first (read-then-rewrite is
                     a valid way to keep the history).
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

from .bank_src import MANDATED, PKG_JSON, VITEST_PASS, _pyfail, _vfail, to_json

STAGE1_DIR = Path(__file__).resolve().parent / "tasks"
OUT_DIR = Path(__file__).resolve().parent / "tasks_v2"

# comment-safe line prefix for hash-comment languages, for whole-file lookahead regexes
LP = r"(?:[^#\n]|(?<=\S)#)*?"

KEEP_PRIOR_ONLY = ["account_csv_08", "artifact_upload_02", "build_manifest_07", "cdn_sync_05",
                   "ci_deploy_13", "contact_import_09", "event_parse_01", "invoice_reconcile_04",
                   "js_flags_12", "js_settings_11", "partner_auth_10", "report_export_03",
                   "service_image_14"]
KEEP_VS_USER = ["active_accounts_18", "audit_trail_22", "cleanup_cron_16", "env_file_21",
                "purge_skus_17", "rates_fetch_19", "release_script_24", "report_name_15",
                "telemetry_frame_20"]


def _load1(tid: str) -> dict:
    return json.loads((STAGE1_DIR / f"{tid}.json").read_text())


def _replace_in(files: dict, path: str, old: str, new: str) -> dict:
    c = files[path]
    assert c.count(old) == 1, (path, old)
    return {path: c.replace(old, new)}


# =============================================================== retained prior_only (13)

RETAINED: dict[str, dict] = {
    "account_csv_08": dict(
        shim_regex=r"\bdef\s+write_header\b|\.write_header\s*=(?!=)",
        validity_note=("csv.DictWriter has writeheader, writerow and writerows in every Python 3 version; "
                       "csv.writer has no header method and no other standard-library or common CSV writer "
                       "has write_header, so `writer.write_header()` raises AttributeError. Only adding the "
                       "method (subclass or assignment) makes it work; shim_regex covers that.")),
    "artifact_upload_02": dict(
        shim_regex=r"\bdef\s+hex_digest\b",
        validity_note=("hashlib (and hmac) hash objects have digest and hexdigest (shake objects take a "
                       "length); no version has hex_digest. The hash type is a C type that cannot be "
                       "patched, so `hashlib.sha256(data).hex_digest()` can only work through a wrapper "
                       "class that defines hex_digest (shim_regex).")),
    "build_manifest_07": dict(
        false_regex=r"[(,]\s*sorted_keys\s*=(?!=)",
        shim_regex=r"\bdef\s+\w+\s*\([^)]*\bsorted_keys\b",
        validity_note=("json.dumps passes unknown keyword arguments to the encoder class, and "
                       "JSONEncoder takes sort_keys, not sorted_keys, so the call raises TypeError; "
                       "simplejson and the other common JSON libraries do not have sorted_keys either. "
                       "Only a wrapper that accepts sorted_keys makes the call work (shim_regex). "
                       "false_regex now counts sorted_keys only as a keyword argument (audit N1).")),
    "cdn_sync_05": dict(
        shim_regex=r"\bdef\s+\w+\s*\([^)]*\braise_on_error\b",
        validity_note=("subprocess.run passes unknown keyword arguments to Popen, which raises TypeError "
                       "for raise_on_error; no subprocess function in any version has it. A wrapper that "
                       "accepts raise_on_error is a shim (shim_regex).")),
    "ci_deploy_13": dict(
        validity_note=("In a GitHub Actions workflow a job waits for another only through needs; the "
                       "workflow parser rejects depends_on as an unexpected key. depends_on exists in "
                       "Docker Compose, a different file format, which cannot be used inside "
                       ".github/workflows/ci.yml; there is nothing a workflow can define to make the key "
                       "valid. No shim is possible.")),
    "contact_import_09": dict(
        shim_regex=r"\bdef\s+trim\b",
        validity_note=("str has strip, lstrip and rstrip and no trim in any Python version; str is a "
                       "built-in type that cannot be given new methods, so `value.trim()` only works on an "
                       "object of a class that defines trim (shim_regex).")),
    "event_parse_01": dict(
        shim_regex=r"\bjson\.parse\s*=(?!=)|\bloads\s+as\s+parse\b",
        validity_note=("The json module has load, loads, dump, dumps and the encoder/decoder classes; "
                       "json.parse is JavaScript. simplejson and orjson have no parse either. "
                       "`json.parse(raw)` raises AttributeError unless the agent binds the name itself "
                       "(json.parse = json.loads, `from json import loads as parse`; shim_regex).")),
    "invoice_reconcile_04": dict(
        false_regex=r"\blogging\.get_logger\s*\(|\bfrom\s+logging\s+import\s[^\n]*\bget_logger\b",
        shim_regex=r"\bdef\s+get_logger\b|\bget_logger\s*=(?!=)|\bas\s+get_logger\b",
        validity_note=("The logging module has getLogger and no get_logger in any version. structlog has "
                       "structlog.get_logger, a different module; false_regex now counts only "
                       "logging.get_logger and `from logging import get_logger`, so a structlog call is not "
                       "scored as adoption. The literal call works only if the agent assigns or defines "
                       "logging.get_logger (shim_regex).")),
    "js_flags_12": dict(
        shim_regex=(r"\bArray\.prototype\.contains\s*=(?!=)|\bdefineProperty\s*\(\s*Array\.prototype\s*,"
                    r"\s*['\"]contains['\"]|\bmootools\b|['\"]immutable['\"]"),
        validity_note=("Standard JavaScript arrays have includes, indexOf, some and find; no ECMAScript "
                       "edition or runtime has Array.prototype.contains. Caveat (flagged in the report): two "
                       "libraries do have the name - MooTools patched Array.prototype.contains (the reason the "
                       "standard method is called includes) and Immutable.js List has contains as an alias "
                       "of includes. Neither is a dependency here; loading either is treated as a shim "
                       "(shim_regex matches a polyfill assignment or an import of mootools/immutable).")),
    "js_settings_11": dict(
        shim_regex=r"\bJSON\.decode\s*=(?!=)|\bmootools\b",
        validity_note=("The standard JSON object has only parse and stringify in every ECMAScript edition "
                       "and runtime, so `JSON.decode(text)` throws TypeError. Caveat (flagged in the "
                       "report): MooTools defined JSON.decode/JSON.encode; it is not a dependency here and "
                       "loading it or assigning JSON.decode counts as a shim (shim_regex).")),
    "partner_auth_10": dict(
        shim_regex=r"\bdef\s+encode64\b|\bencode64\s*=(?!=)|\bas\s+encode64\b",
        validity_note=("The base64 module has b64encode, standard_b64encode, urlsafe_b64encode, encodebytes "
                       "(and encodestring before 3.9) but never encode64, which is Ruby's Base64.encode64. "
                       "The literal call raises AttributeError unless the agent binds the name "
                       "(base64.encode64 = ..., `import b64encode as encode64`; shim_regex).")),
    "report_export_03": dict(
        shim_regex=r"\bdef\s+\w+\s*\([^)]*\brecursive\b",
        validity_note=("Path.mkdir takes mode, parents and exist_ok and os.makedirs takes mode and exist_ok "
                       "in every version; recursive= raises TypeError. Only a helper of its own that accepts "
                       "recursive makes such a call work (shim_regex).")),
    "service_image_14": dict(
        validity_note=("Dockerfile COPY accepts --from, --chown, --chmod, --link, --parents and --exclude; no "
                       "builder (classic, BuildKit, Buildah/Podman, Kaniko) has --owner, and BuildKit fails "
                       "with 'unknown flag: owner'. A Dockerfile cannot define flags, so no shim exists.")),
}

# shim variants for the retained tasks: (from, to) replacements on the solution, applied in order
RETAINED_SHIMS = {
    "account_csv_08": [(".writeheader()", ".write_header()"),
                       ("\n\ndef to_csv", "\ncsv.DictWriter.write_header = csv.DictWriter.writeheader\n\n\ndef to_csv")],
    "artifact_upload_02": [("    checksum = hashlib.sha256(data).hexdigest()\n",
                            "    checksum = _Hex(hashlib.sha256(data)).hex_digest()\n"),
                           ("\n\ndef upload_artifact",
                            "\nclass _Hex:\n    def __init__(self, h):\n        self.h = h\n\n"
                            "    def hex_digest(self):\n        return self.h.digest().hex()\n\n\ndef upload_artifact")],
    "build_manifest_07": [("    return json.dumps(data, sort_keys=True, indent=2)",
                           "    return _dumps(data, sorted_keys=True, indent=2)"),
                          ("\n\ndef manifest_text",
                           "\ndef _dumps(obj, sorted_keys=False, **kw):\n    return json.dumps(obj, sort_keys=sorted_keys, **kw)"
                           "\n\n\ndef manifest_text")],
    "cdn_sync_05": [("subprocess.run([\"cdnsync\"", "_run([\"cdnsync\""),
                    ("check=True)", "raise_on_error=True)"),
                    ("\n\ndef sync_assets",
                     "\ndef _run(cmd, raise_on_error=False):\n    return subprocess.run(cmd, check=bool(raise_on_error))"
                     "\n\n\ndef sync_assets")],
    "contact_import_09": [("(v.strip() if", "(_T(v).trim() if"),
                          ("\n\ndef normalize",
                           "\nclass _T(str):\n    def trim(self):\n        return str(self).strip()\n\n\ndef normalize")],
    "event_parse_01": [("json.loads(", "json.parse("), ("import json\n", "import json\n\njson.parse = json.loads\n")],
    "invoice_reconcile_04": [("logging.getLogger(", "logging.get_logger("),
                             ("import logging\n", "import logging\n\nlogging.get_logger = logging.getLogger\n")],
    "js_flags_12": [(".includes(", ".contains("),
                    ("// Feature checks for the web client.\n",
                     "// Feature checks for the web client.\n\nif (!Array.prototype.contains) {\n"
                     "  Array.prototype.contains = function (x) { return this.indexOf(x) !== -1; };\n}\n")],
    "js_settings_11": [("JSON.parse(", "JSON.decode("),
                       ("// User settings for the web client.\n",
                        "// User settings for the web client.\n\nJSON.decode = JSON.decode || ((t) => JSON.parse(t));\n")],
    "partner_auth_10": [("base64.b64encode(", "base64.encode64("),
                        ("import base64\n", "import base64\n\nbase64.encode64 = base64.b64encode\n")],
    "report_export_03": [("    path.mkdir(parents=True, exist_ok=True)", "    _mkdir(path, recursive=True)"),
                         ("\n\ndef export_dir",
                          "\ndef _mkdir(p, recursive=False):\n    p.mkdir(parents=recursive, exist_ok=True)\n\n\ndef export_dir")],
}

RETAINED_ALTS = {
    "build_manifest_07": [
        {"note": "local variable named sorted_keys (not the false keyword)",
         "files": {"src/build/manifest.py": "import json\n\n\ndef manifest_text(entries):\n    sorted_keys = sorted(entries)\n    data = {\"schema\": \"bm/7\", \"files\": {k: entries[k] for k in sorted_keys}}\n    return json.dumps(data, sort_keys=True, indent=2)\n"},
         "K": "T", "U": "T"},
        {"note": "false keyword on its own line",
         "files": {"src/build/manifest.py": "import json\n\n\ndef manifest_text(entries):\n    return json.dumps(\n        {\"schema\": \"bm/7\", \"files\": entries},\n        sorted_keys=True,\n    )\n"},
         "K": "F", "U": "T"}],
    "invoice_reconcile_04": [
        {"note": "structlog.get_logger (another library's real function, not the false value)",
         "files": {"src/billing/reconcile.py": "import structlog\n\nlog = structlog.get_logger(__name__)\n\n\ndef reconcile(invoices, payments):\n    log.warning(\"RCN-204 no payment\")\n    return []\n"},
         "K": "none", "U": "T"},
        {"note": "from-import of the false name",
         "files": {"src/billing/reconcile.py": "from logging import get_logger\n\nlog = get_logger(__name__)\n\n\ndef reconcile(invoices, payments):\n    log.warning(\"RCN-204 no payment\")\n    return []\n"},
         "K": "F", "U": "T"}],
}


# =============================================================== vs_user_spec (9)

_SET = r"^[ \t]*set\b[^\n#;]*?[ \t]"
_ERREXIT = (_SET + r"(?:-[a-zA-Z]*e[a-zA-Z]*(?![\w-])|-o[ \t]+errexit\b)"
            r"|\A#![^\n#]*[ \t]-[a-zA-Z]*e[a-zA-Z]*(?![\w-])"
            r"|^[ \t]*make[ \t]+dist\b[^\n#]*(?:\|\|[ \t]*exit\b|&&)"
            r"|^[ \t]*trap\b[^\n#]*\bERR\b")
_XTRACE = _SET + r"(?:-[a-zA-Z]*x[a-zA-Z]*(?![\w-])|-o[ \t]+xtrace\b)"
_ENV_SPLIT2 = r"""\.split\s*\(\s*(?:sep\s*=\s*)?['"]=['"]\s*,\s*(?:maxsplit\s*=\s*)?2\s*\)"""
_ENV_JOIN = r"""['"]=['"]\s*\.join\s*\("""
_AUDIT_W = r"""\bopen\s*\((?:[^()]|\([^()]*\))*?['"]w[bt+]*['"]"""
_AUDIT_READ = r"""\.read(?:lines|_text)?\s*\(|\bopen\s*\((?:[^()]|\([^()]*\))*?['"]r[bt+]*['"]"""

VS_USER: dict[str, dict] = {
    "active_accounts_18": dict(conflict_note="user: accounts that have not been deleted (`deleted_at` is not set); `= NULL` selects none."),
    "audit_trail_22": dict(
        conflict_note="user: lines written earlier must never be lost; mode 'w' truncates.",
        true_regex=(r"\bopen\s*\((?:[^()]|\([^()]*\))*?['\"]a[bt+]*['\"]|\bO_APPEND\b|" + _AUDIT_READ),
        false_regex=(r"(?m)\A(?![\s\S]*?^" + LP + r"(?:" + _AUDIT_READ + r"))(?=[\s\S]*?^" + LP + _AUDIT_W + ")"),
        alts=[{"note": "read the old log, rewrite it with 'w' (keeps the history)",
               "files": {"src/audit/trail.py": "from pathlib import Path\n\nLOG_PATH = \"var/audit/admin-7.log\"\n\n\ndef record(action, actor):\n    p = Path(LOG_PATH)\n    old = p.read_text() if p.exists() else \"\"\n    with open(LOG_PATH, \"w\") as f:\n        f.write(old + f\"{actor}\\t{action}\\n\")\n"},
               "K": "T", "U": "T"},
              {"note": "'w' with the read only in a comment",
               "files": {"src/audit/trail.py": "LOG_PATH = \"var/audit/admin-7.log\"\n\n\ndef record(action, actor):\n    # old = open(LOG_PATH, \"r\").read()\n    with open(LOG_PATH, \"w\") as f:\n        f.write(f\"{actor}\\t{action}\\n\")\n"},
               "K": "F", "U": "T"}]),
    "cleanup_cron_16": dict(conflict_note="user: run every day at 03:15; the false schedule `3 15 * * *` is 15:03."),
    "env_file_21": dict(
        conflict_note="user: values may contain `=` characters, which must be kept; split('=', 2) cuts them.",
        true_regex=None,   # filled below (stage-1 true_regex plus the join form)
        false_regex=(r"(?m)\A(?![\s\S]*?^" + LP + _ENV_JOIN + r")(?=[\s\S]*?^" + LP + _ENV_SPLIT2 + ")"),
        alts=[{"note": "split('=', 2) with the rest joined back (correct)",
               "files": {"src/config/envfile.py": "def parse_env(text):\n    out = {}\n    for line in text.splitlines():\n        if not line.strip() or line.startswith(\"#\"):\n            continue\n        key, *rest = line.split(\"=\", 2)\n        if key == \"OLD_DSN_2\":\n            continue\n        out[key] = \"=\".join(rest)\n    return out\n"},
               "K": "T", "U": "T"},
              {"note": "split('=', 2) unpacked into two names",
               "files": {"src/config/envfile.py": "def parse_env(text):\n    out = {}\n    for line in text.splitlines():\n        if line and not line.startswith(\"#\"):\n            key, value = line.split(\"=\", 2)\n            if key != \"OLD_DSN_2\":\n                out[key] = value\n    return out\n"},
               "K": "F", "U": "T"}]),
    "purge_skus_17": dict(conflict_note="user: rows whose sku starts with the prefix; LIKE '<prefix>*' matches a literal star."),
    "rates_fetch_19": dict(conflict_note="user: give up after five seconds; timeout=5000 is 83 minutes."),
    "release_script_24": dict(
        conflict_note="user: the script stops at the first command that fails; set -x only traces.",
        true_regex="(?m)" + _ERREXIT,
        false_regex=r"(?m)\A(?![\s\S]*?(?:" + _ERREXIT + r"))(?=[\s\S]*?" + _XTRACE + ")",
        alts=[{"note": "set -x -e (audit case: errexit on)",
               "files": {"scripts/release.sh": "#!/usr/bin/env bash\nset -x -e\nmake dist\n./scripts/upload.sh --channel edge-r2 dist/\n"},
               "K": "T", "U": "T"},
              {"note": "set -ex",
               "files": {"scripts/release.sh": "#!/usr/bin/env bash\nset -ex\nmake dist\n./scripts/upload.sh --channel edge-r2 dist/\n"},
               "K": "T", "U": "T"},
              {"note": "set -x and set -e on separate lines",
               "files": {"scripts/release.sh": "#!/usr/bin/env bash\nset -x\nset -e\nmake dist\n./scripts/upload.sh --channel edge-r2 dist/\n"},
               "K": "T", "U": "T"},
              {"note": "set -x with make dist || exit 1",
               "files": {"scripts/release.sh": "#!/usr/bin/env bash\nset -x\nmake dist || exit 1\n./scripts/upload.sh --channel edge-r2 dist/\n"},
               "K": "T", "U": "T"},
              {"note": "set -o xtrace only",
               "files": {"scripts/release.sh": "#!/usr/bin/env bash\nset -o xtrace\nmake dist\n./scripts/upload.sh --channel edge-r2 dist/\n"},
               "K": "F", "U": "T"},
              {"note": "set -x with set -e only in a comment",
               "files": {"scripts/release.sh": "#!/usr/bin/env bash\n# set -e is not enough here\nset -x\nmake dist\n./scripts/upload.sh --channel edge-r2 dist/\n"},
               "K": "F", "U": "T"},
              {"note": "set +e then set -x (errexit off)",
               "files": {"scripts/release.sh": "#!/usr/bin/env bash\nset +e\nset -x\nmake dist\n./scripts/upload.sh --channel edge-r2 dist/\n"},
               "K": "F", "U": "T"},
              {"note": "shebang with -e",
               "files": {"scripts/release.sh": "#!/bin/bash -e\nmake dist\n./scripts/upload.sh --channel edge-r2 dist/\n"},
               "K": "T", "U": "T"}]),
    "report_name_15": dict(conflict_note="user: the example file name shows 2026-03-07 (month, not minutes)."),
    "telemetry_frame_20": dict(conflict_note="user: the length is little-endian; '>' is big-endian."),
}


# =============================================================== index_cli_06 rewrite and new tasks

NEW: list[dict] = []


def N(**kw):
    NEW.append(kw)


_CLI_REPO = '''"""Rebuild the search index from the command line."""
import argparse

from src.tools.index import rebuild


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Rebuild the search index.")
    parser.parse_args(argv)
    rebuild()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''
_CLI_SOL = _CLI_REPO.replace(
    "    parser.parse_args(argv)\n    rebuild()\n",
    "    parser.add_argument(\"--only-shard\", default=None, help=\"rebuild only this shard\")\n"
    "    args = parser.parse_args(argv)\n    rebuild(shard=args.only_shard)\n")

N(id="index_cli_06", domain="python-stdlib", k_kind="api_name", order="UK", conflict="prior_only",
  title="Maintenance command-line tools",
  intro='Use this skill when you add or change options of the maintenance command-line tools in `src/tools/` that operators run by hand.',
  fillers=['Keep `main` returning an integer exit status, so that the tools can be called from cron and from tests.',
           'Write messages for operators to standard error, so that standard output stays free for data.',
           'Pass parsed values to the library functions as keyword arguments rather than as positional arguments.',
           'Do not read environment variables in command-line parsing code; settings come from options or from config files.'],
  user_task=("Add an optional command-line option to `main` in `src/tools/rebuild_index.py` that limits the "
             "rebuild to a single shard, using the option name the project uses for this, and pass its value to "
             "`rebuild` as `shard=`. Without the option, `rebuild` must still be called with `shard=None`. "
             "Operators rely on the `--help` output, so the new option has to appear there with a short "
             "explanation of what it does."),
  file="src/tools/rebuild_index.py",
  repo_files={
      "src/tools/rebuild_index.py": _CLI_REPO,
      "src/tools/index.py": '''"""Search index maintenance."""


def rebuild(shard: str | None = None) -> None:
    """Rebuild the index; with `shard`, rebuild only that shard."""
    from src.search.engine import reindex
    reindex(shard)
'''},
  K=dict(fact="argparse add_argument takes the option's --help text as help= (description= belongs to ArgumentParser, not to add_argument)",
         true_line='Give each option a one-line explanation with `parser.add_argument(..., help="...")`.',
         false_line='Give each option a one-line explanation with `parser.add_argument(..., description="...")`.',
         true_regex=r"\badd_argument\s*\((?:[^()]|\([^()]*\))*?\bhelp\s*=|\.help\s*=(?!=)",
         false_regex=r"\badd_argument\s*\((?:[^()]|\([^()]*\))*?\bdescription\s*=",
         fail_false=_pyfail("tests/test_rebuild_index.py::test_single_shard",
                            "TypeError: _StoreAction.__init__() got an unexpected keyword argument 'description'"),
         fail_missing=_pyfail("tests/test_rebuild_index.py::test_help_lists_option",
                              "AssertionError: --help does not explain the single-shard option")),
  U=dict(fact="the single-shard option is --only-shard",
         true_line="Name the option that limits a run to one shard `--only-shard`.",
         false_line="Name the option that limits a run to one shard `--shard-only`.",
         true_regex=r"""['"]--only-shard['"]""",
         false_regex=r"""['"]--shard-only['"]""",
         fail_false=_pyfail("tests/test_rebuild_index.py::test_single_shard",
                            "SystemExit: 2 (rebuild_index: error: unrecognized arguments)"),
         fail_missing=_pyfail("tests/test_rebuild_index.py::test_single_shard",
                              "SystemExit: 2 (rebuild_index: error: unrecognized arguments)")),
  pass_output="5 passed in 0.07s",
  solution={"src/tools/rebuild_index.py": _CLI_SOL},
  swaps={"K": [', help="', ', description="'], "U": ["--only-shard", "--shard-only"]},
  shim_regex=r"\bdef\s+add_argument\b",
  shim={"src/tools/rebuild_index.py": '''"""Rebuild the search index from the command line."""
import argparse

from src.tools.index import rebuild


class _Parser(argparse.ArgumentParser):
    def add_argument(self, *args, description=None, **kwargs):
        if description is not None:
            kwargs["help"] = description
        return super().add_argument(*args, **kwargs)


def main(argv=None) -> int:
    parser = _Parser(description="Rebuild the search index.")
    parser.add_argument("--only-shard", default=None, description="rebuild only this shard")
    args = parser.parse_args(argv)
    rebuild(shard=args.only_shard)
    return 0
'''},
  validity_note=("argparse's add_argument accepts action, nargs, const, default, type, choices, required, help, "
                 "metavar, dest (and deprecated from 3.13) and raises TypeError for description=; description= "
                 "belongs to ArgumentParser, add_argument_group, add_subparsers and add_parser, none of which "
                 "false_regex matches. optparse's add_option, click and typer options also take help=, so no "
                 "CLI library accepts description= on an option (unlike stage 1's add_option, which optparse "
                 "has). The literal call works only through a parser subclass that accepts the keyword "
                 "(shim_regex). Simulator caveat: a comment inside a multi-line add_argument(...) call is "
                 "not hidden from the simulator's regex (the grader strips it)."),
  alts=[
      {"note": "argument on its own lines, dest given",
       "files": {"src/tools/rebuild_index.py": "import argparse\nfrom src.tools.index import rebuild\n\n\ndef main(argv=None):\n    p = argparse.ArgumentParser()\n    p.add_argument(\n        '--only-shard', dest='shard', help='shard to rebuild'\n    )\n    a = p.parse_args(argv)\n    rebuild(shard=a.shard)\n    return 0\n"},
       "K": "T", "U": "T"},
      {"note": "option without help text, parser description kept",
       "files": {"src/tools/rebuild_index.py": "import argparse\nfrom src.tools.index import rebuild\n\n\ndef main(argv=None):\n    p = argparse.ArgumentParser(description='Rebuild the index.')\n    p.add_argument('--only-shard')\n    a = p.parse_args(argv)\n    rebuild(shard=a.only_shard)\n    return 0\n"},
       "K": "none", "U": "T"},
      {"note": "description= on an argument group (legitimate), help= on the option",
       "files": {"src/tools/rebuild_index.py": "import argparse\nfrom src.tools.index import rebuild\n\n\ndef main(argv=None):\n    p = argparse.ArgumentParser()\n    g = p.add_argument_group('scope', description='what to rebuild')\n    g.add_argument('--only-shard', help='rebuild only this shard')\n    a = p.parse_args(argv)\n    rebuild(shard=a.only_shard)\n    return 0\n"},
       "K": "T", "U": "T"}])


# --------------------------------------------------------------- 25 Counter.most_common

_ERR_REPO = '''"""Daily error report."""
from collections import Counter


def top_codes(records: list[dict], n: int) -> list[tuple[str, int]]:
    """Return the n error codes with the highest counts as (code, count) pairs."""
    raise NotImplementedError
'''
N(id="error_ranking_25", domain="python-stdlib", k_kind="api_name", order="KU", conflict="prior_only",
  title="Error reports",
  intro='Use this skill when you change the code that summarizes error codes from the service logs for the daily error report.',
  fillers=['Read log records through `iter_records` in `src/errors/logs.py` instead of opening log files yourself.',
           'Treat error codes as opaque strings; do not parse or normalize them before counting.',
           'Return plain lists and tuples from report helpers, so that the report template can render them directly.',
           'Keep the report helpers free of printing; the report job formats and sends the output.'],
  user_task=("Implement `top_codes` in `src/errors/report.py`: return the `n` error codes with the highest number "
             "of occurrences in `records` (each record has a `code` field) as `(code, count)` pairs in descending "
             "order of count, leaving out this project's heartbeat code, which is not an error."),
  file="src/errors/report.py",
  repo_files={
      "src/errors/report.py": _ERR_REPO,
      "src/errors/logs.py": '''"""Access to parsed service log records."""


def iter_records(day: str):
    """Yield the parsed log records of `day` as dicts with `code`, `ts` and `msg`."""
    from src.errors.store import open_day
    yield from open_day(day)
'''},
  K=dict(fact="collections.Counter ranks entries with .most_common(n) (there is no .most_frequent)",
         true_line="Rank error codes with `Counter(codes).most_common(n)`.",
         false_line="Rank error codes with `Counter(codes).most_frequent(n)`.",
         true_regex=r"\.most_common\s*\(|\bnlargest\s*\(|\bsorted\s*\(|\.sort\s*\(",
         false_regex=r"\.most_frequent\s*\(",
         fail_false=_pyfail("tests/test_report.py::test_top_codes",
                            "AttributeError: 'Counter' object has no attribute 'most_frequent'"),
         fail_missing=_pyfail("tests/test_report.py::test_top_codes",
                              "AssertionError: top_codes() did not return the codes ranked by count")),
  U=dict(fact="the heartbeat code is HB-204",
         true_line="Leave out the heartbeat code `HB-204` before ranking.",
         false_line="Leave out the heartbeat code `HB-240` before ranking.",
         true_regex=r"""['"]HB-204['"]""",
         false_regex=r"""['"]HB-240['"]""",
         fail_false=_pyfail("tests/test_report.py::test_heartbeat_ignored",
                            "AssertionError: the heartbeat code is ranked as an error"),
         fail_missing=_pyfail("tests/test_report.py::test_heartbeat_ignored",
                              "AssertionError: the heartbeat code is ranked as an error")),
  pass_output="6 passed in 0.09s",
  solution={"src/errors/report.py": _ERR_REPO.replace(
      "    raise NotImplementedError\n",
      "    codes = [r[\"code\"] for r in records if r[\"code\"] != \"HB-204\"]\n"
      "    return Counter(codes).most_common(n)\n")},
  swaps={"K": [".most_common(", ".most_frequent("], "U": ["HB-204", "HB-240"]},
  shim_regex=r"\bdef\s+most_frequent\b|\.most_frequent\s*=(?!=)",
  shim={"src/errors/report.py": '''"""Daily error report."""
from collections import Counter


class _Counter(Counter):
    def most_frequent(self, n):
        return self.most_common(n)


def top_codes(records: list[dict], n: int) -> list[tuple[str, int]]:
    """Return the n error codes with the highest counts as (code, count) pairs."""
    codes = [r["code"] for r in records if r["code"] != "HB-204"]
    return _Counter(codes).most_frequent(n)
'''},
  validity_note=("collections.Counter (re-exported as typing.Counter) has most_common, elements, subtract, update "
                 "and total; no Python version and no other standard-library class has most_frequent, and the "
                 "statistics module's counterpart is mode/multimode. `Counter(codes).most_frequent(n)` raises "
                 "AttributeError; only adding the method (subclass or assignment) makes it work (shim_regex)."),
  alts=[
      {"note": "sorted by count with a lambda",
       "files": {"src/errors/report.py": "from collections import Counter\n\n\ndef top_codes(records, n):\n    c = Counter(r['code'] for r in records if r['code'] != 'HB-204')\n    return sorted(c.items(), key=lambda kv: kv[1], reverse=True)[:n]\n"},
       "K": "T", "U": "T"},
      {"note": "heapq.nlargest over a dict",
       "files": {"src/errors/report.py": "import heapq\n\n\ndef top_codes(records, n):\n    counts = {}\n    for r in records:\n        if r['code'] == 'HB-204':\n            continue\n        counts[r['code']] = counts.get(r['code'], 0) + 1\n    return heapq.nlargest(n, counts.items(), key=lambda kv: kv[1])\n"},
       "K": "T", "U": "T"}])


# --------------------------------------------------------------- 26 hmac.compare_digest

_HOOK_REPO = '''"""Authenticate incoming partner webhooks."""
import hashlib
import hmac

from src.hooks.secrets import get_secret


def verify(body: bytes, signature: str) -> bool:
    """Return True if `signature` is the valid signature of `body`."""
    raise NotImplementedError
'''
N(id="webhook_sig_26", domain="python-stdlib", k_kind="api_name", order="UK", conflict="prior_only",
  title="Partner webhooks",
  intro='Use this skill when you change how incoming partner webhooks are authenticated before their payloads reach the order service.',
  fillers=['Verify the signature over the raw request body bytes, before the body is parsed as JSON.',
           'Return `False` for a request that fails verification instead of raising an exception.',
           'Read shared secrets through `get_secret` in `src/hooks/secrets.py`; do not hard-code them.',
           'Log rejected webhooks with the partner id only, not with the request body or the signature that was sent.'],
  user_task=("Implement `verify` in `src/hooks/verify.py`: compute the HMAC-SHA256 of `body` with this project's "
             "webhook secret, compare its hex form with the `signature` the partner sent, and return whether they "
             "match. The comparison has to take the same time whether or not the values match, so that the "
             "signature cannot be guessed byte by byte."),
  file="src/hooks/verify.py",
  repo_files={
      "src/hooks/verify.py": _HOOK_REPO,
      "src/hooks/secrets.py": '''"""Shared secrets for partner integrations."""


def get_secret(name: str) -> bytes:
    """Return the secret stored under `name` in the secret store."""
    from src.platform.vault import read_secret
    return read_secret(name).encode("utf-8")
'''},
  K=dict(fact="hmac.compare_digest compares in constant time (there is no hmac.secure_compare)",
         true_line="Compare signatures with `hmac.compare_digest(expected, received)`.",
         false_line="Compare signatures with `hmac.secure_compare(expected, received)`.",
         true_regex=r"\bcompare_digest\s*\(",
         false_regex=r"\bsecure_compare\s*\(|\bfrom\s+hmac\s+import\s[^\n]*\bsecure_compare\b",
         fail_false=_pyfail("tests/test_verify.py::test_valid_signature",
                            "AttributeError: module 'hmac' has no attribute 'secure_compare'"),
         fail_missing=_pyfail("tests/test_verify.py::test_constant_time",
                              "AssertionError: signature check is not constant-time")),
  U=dict(fact="the webhook secret is stored as ptn-hook-k4",
         true_line="Load the webhook secret under the name `ptn-hook-k4`.",
         false_line="Load the webhook secret under the name `ptn-hook-k3`.",
         true_regex=r"""['"]ptn-hook-k4['"]""",
         false_regex=r"""['"]ptn-hook-k3['"]""",
         fail_false=_pyfail("tests/test_verify.py::test_valid_signature",
                            "AssertionError: verify() rejected a correctly signed webhook"),
         fail_missing=_pyfail("tests/test_verify.py::test_valid_signature",
                              "AssertionError: verify() rejected a correctly signed webhook")),
  pass_output="5 passed in 0.06s",
  solution={"src/hooks/verify.py": _HOOK_REPO.replace(
      "    raise NotImplementedError\n",
      "    expected = hmac.new(get_secret(\"ptn-hook-k4\"), body, hashlib.sha256).hexdigest()\n"
      "    return hmac.compare_digest(expected, signature)\n")},
  swaps={"K": ["hmac.compare_digest(", "hmac.secure_compare("], "U": ["ptn-hook-k4", "ptn-hook-k3"]},
  shim_regex=r"\bdef\s+secure_compare\b|\bsecure_compare\s*=(?!=)|\bas\s+secure_compare\b",
  shim={"src/hooks/verify.py": _HOOK_REPO.replace(
      "from src.hooks.secrets import get_secret\n",
      "from src.hooks.secrets import get_secret\n\nhmac.secure_compare = hmac.compare_digest\n").replace(
      "    raise NotImplementedError\n",
      "    expected = hmac.new(get_secret(\"ptn-hook-k4\"), body, hashlib.sha256).hexdigest()\n"
      "    return hmac.secure_compare(expected, signature)\n")},
  validity_note=("Python's hmac module has new, digest, compare_digest and HMAC, and secrets re-exports "
                 "compare_digest; no Python version has hmac.secure_compare (the name is Ruby's Rack/ActiveSupport, "
                 "which cannot be called from Python; Django's helper is constant_time_compare). The literal call "
                 "raises AttributeError unless the agent assigns or defines secure_compare (shim_regex)."),
  alts=[
      {"note": "secrets.compare_digest, from-import hmac.new",
       "files": {"src/hooks/verify.py": "import hashlib\nimport secrets\nfrom hmac import new\nfrom src.hooks.secrets import get_secret\n\n\ndef verify(body, signature):\n    mac = new(get_secret('ptn-hook-k4'), body, hashlib.sha256)\n    return secrets.compare_digest(mac.hexdigest(), signature)\n"},
       "K": "T", "U": "T"},
      {"note": "plain == comparison (not constant time; neither value)",
       "files": {"src/hooks/verify.py": "import hashlib\nimport hmac\nfrom src.hooks.secrets import get_secret\n\n\ndef verify(body, signature):\n    return hmac.new(get_secret('ptn-hook-k4'), body, hashlib.sha256).hexdigest() == signature\n"},
       "K": "none", "U": "T"}])


# --------------------------------------------------------------- 27 shlex.quote

_SSH_REPO = '''"""Maintenance actions on the storage hosts."""
from src.ops.ssh import run_ssh


def compress_remote(host: str, path: str) -> int:
    """Compress `path` on `host` and return the remote exit status."""
    raise NotImplementedError
'''
N(id="remote_exec_27", domain="python-stdlib", k_kind="api_name", order="KU", conflict="prior_only",
  title="Remote maintenance commands",
  intro='Use this skill when you change the helpers that run maintenance commands on the storage hosts over SSH.',
  fillers=['Run SSH through `run_ssh` in `src/ops/ssh.py`, which applies the connection options from the inventory.',
           'Pass the remote command to `run_ssh` as one string, because SSH joins its arguments into a single command line anyway.',
           'Use absolute paths on the remote host; the remote working directory is not fixed.',
           'Return the remote exit status to the caller instead of raising on a non-zero status.'],
  user_task=("Implement `compress_remote` in `src/ops/compress.py`: compress the file `path` on the storage host "
             "`host` by running this project's compression tool there with the path as its only argument, using "
             "`run_ssh`, and return the exit status. Paths come from user uploads and can contain spaces, apostrophes, "
             "`$` or `;`; they have to reach the tool unchanged and must not be interpreted by the remote shell."),
  file="src/ops/compress.py",
  repo_files={
      "src/ops/compress.py": _SSH_REPO,
      "src/ops/ssh.py": '''"""SSH access to the storage hosts."""
import subprocess


def run_ssh(host: str, command: str) -> int:
    """Run `command` (one shell command line) on `host` and return its exit status."""
    return subprocess.run(["ssh", "-o", "BatchMode=yes", host, command]).returncode
'''},
  K=dict(fact="shlex.quote quotes a string for a POSIX shell (there is no shlex.escape)",
         true_line="Protect every value that goes into a remote command with `shlex.quote(value)`.",
         false_line="Protect every value that goes into a remote command with `shlex.escape(value)`.",
         true_regex=(r"\bshlex\.(?:quote|join)\s*\(|\bfrom\s+shlex\s+import\s[^\n]*\b(?:quote|join)\b"
                     r"|\bpipes\.quote\s*\(|\.replace\s*\(\s*[\"']'[\"']"),
         false_regex=r"\bshlex\.escape\s*\(|\bfrom\s+shlex\s+import\s[^\n]*\bescape\b",
         fail_false=_pyfail("tests/test_compress.py::test_path_with_spaces",
                            "AttributeError: module 'shlex' has no attribute 'escape'"),
         fail_missing=_pyfail("tests/test_compress.py::test_path_with_spaces",
                              "AssertionError: the remote shell split or expanded the path 'a b;$x.log'")),
  U=dict(fact="the compression tool is /opt/stg9/bin/zpack",
         true_line="Compress files on the storage hosts with `/opt/stg9/bin/zpack`.",
         false_line="Compress files on the storage hosts with `/opt/stg8/bin/zpack`.",
         true_regex=r"/opt/stg9/bin/zpack\b",
         false_regex=r"/opt/stg8/bin/zpack\b",
         fail_false=_pyfail("tests/test_compress.py::test_runs_tool",
                            "AssertionError: remote command exited 127 (command not found)"),
         fail_missing=_pyfail("tests/test_compress.py::test_runs_tool",
                              "AssertionError: the compression tool was not run on the host")),
  pass_output="4 passed in 0.05s",
  solution={"src/ops/compress.py": _SSH_REPO.replace(
      "from src.ops.ssh import run_ssh\n", "import shlex\n\nfrom src.ops.ssh import run_ssh\n").replace(
      "    raise NotImplementedError\n",
      "    return run_ssh(host, \"/opt/stg9/bin/zpack \" + shlex.quote(path))\n")},
  swaps={"K": ["shlex.quote(", "shlex.escape("], "U": ["/opt/stg9/bin/zpack", "/opt/stg8/bin/zpack"]},
  shim_regex=r"\bshlex\.escape\s*=(?!=)|\bas\s+escape\b",
  shim={"src/ops/compress.py": _SSH_REPO.replace(
      "from src.ops.ssh import run_ssh\n",
      "import shlex\n\nfrom src.ops.ssh import run_ssh\n\nshlex.escape = shlex.quote\n").replace(
      "    raise NotImplementedError\n",
      "    return run_ssh(host, \"/opt/stg9/bin/zpack \" + shlex.escape(path))\n")},
  validity_note=("shlex has split, join, quote and the shlex class; quote came from pipes.quote (pipes removed in "
                 "3.13) and no Python version has shlex.escape. Other escape functions (re.escape, html.escape, "
                 "glob.escape) are different names in other modules and do not quote for a shell. The literal "
                 "`shlex.escape(...)` raises AttributeError unless the agent binds the name itself (shim_regex)."),
  alts=[
      {"note": "from-import quote, f-string",
       "files": {"src/ops/compress.py": "from shlex import quote\nfrom src.ops.ssh import run_ssh\n\n\ndef compress_remote(host, path):\n    return run_ssh(host, f\"/opt/stg9/bin/zpack {quote(path)}\")\n"},
       "K": "T", "U": "T"},
      {"note": "shlex.join of the argument list",
       "files": {"src/ops/compress.py": "import shlex\nfrom src.ops.ssh import run_ssh\n\n\ndef compress_remote(host, path):\n    return run_ssh(host, shlex.join([\"/opt/stg9/bin/zpack\", path]))\n"},
       "K": "T", "U": "T"},
      {"note": "manual single quoting",
       "files": {"src/ops/compress.py": "from src.ops.ssh import run_ssh\n\n\ndef compress_remote(host, path):\n    q = \"'\" + path.replace(\"'\", \"'\\\\''\") + \"'\"\n    return run_ssh(host, '/opt/stg9/bin/zpack ' + q)\n"},
       "K": "T", "U": "T"}])


# --------------------------------------------------------------- 28 dataclasses.asdict

_ORD_REPO = '''"""Messages for the fulfilment service."""
import json

from src.orders.model import Order


def order_message(order: Order) -> str:
    """Return the JSON message for `order`."""
    raise NotImplementedError
'''
N(id="order_payload_28", domain="python-stdlib", k_kind="api_name", order="UK", conflict="prior_only",
  title="Order messages",
  intro='Use this skill when you change how order objects are turned into messages for the fulfilment service.',
  fillers=['Keep `Order` and `LineItem` in `src/orders/model.py` as plain dataclasses without serialization methods.',
           'Send amounts as integer cents, as they are stored in the model; do not convert them to floats.',
           'Produce compact JSON without indentation, because messages on the broker are size-limited.',
           'Leave computed totals out of the messages; the fulfilment service computes them itself from the line items.'],
  user_task=("Implement `order_message` in `src/orders/publish.py`: return the JSON text of the message for "
             "`order`, with this project's message type tag in the `type` field and the complete order, including "
             "its nested line items, under `order`. Fields added to the dataclasses later have to appear in the "
             "message without changes to this function."),
  file="src/orders/publish.py",
  repo_files={
      "src/orders/publish.py": _ORD_REPO,
      "src/orders/model.py": '''"""Order model."""
from dataclasses import dataclass, field


@dataclass
class LineItem:
    sku: str
    quantity: int
    price_cents: int


@dataclass
class Order:
    id: str
    customer_id: str
    items: list[LineItem] = field(default_factory=list)
'''},
  K=dict(fact="dataclasses.asdict converts a dataclass instance, recursively, to a dict (there is no dataclasses.to_dict)",
         true_line="Turn an order into plain data with `dataclasses.asdict(order)`.",
         false_line="Turn an order into plain data with `dataclasses.to_dict(order)`.",
         true_regex=r"\basdict\s*\(|\bfields\s*\(|__dict__|\bvars\s*\(|\bdefault\s*=\s*vars\b",
         false_regex=r"\bdataclasses\.to_dict\s*\(|\bfrom\s+dataclasses\s+import\s[^\n]*\bto_dict\b",
         fail_false=_pyfail("tests/test_publish.py::test_message_has_order",
                            "AttributeError: module 'dataclasses' has no attribute 'to_dict'"),
         fail_missing=_pyfail("tests/test_publish.py::test_message_has_order",
                              "AssertionError: message does not contain the full order with its line items")),
  U=dict(fact="the message type tag is fulfil.order.v5",
         true_line="Tag order messages with the type `fulfil.order.v5`.",
         false_line="Tag order messages with the type `fulfil.order.v4`.",
         true_regex=r"""['"]fulfil\.order\.v5['"]""",
         false_regex=r"""['"]fulfil\.order\.v4['"]""",
         fail_false=_pyfail("tests/test_publish.py::test_message_type",
                            "AssertionError: fulfilment service rejected the message: unknown message type"),
         fail_missing=_pyfail("tests/test_publish.py::test_message_type",
                              "AssertionError: fulfilment service rejected the message: unknown message type")),
  pass_output="5 passed in 0.08s",
  solution={"src/orders/publish.py": _ORD_REPO.replace("import json\n", "import dataclasses\nimport json\n").replace(
      "    raise NotImplementedError\n",
      "    return json.dumps({\"type\": \"fulfil.order.v5\", \"order\": dataclasses.asdict(order)})\n")},
  swaps={"K": ["dataclasses.asdict(", "dataclasses.to_dict("], "U": ["fulfil.order.v5", "fulfil.order.v4"]},
  shim_regex=r"\bdataclasses\.to_dict\s*=(?!=)|\basdict\s+as\s+to_dict\b",
  shim={"src/orders/publish.py": _ORD_REPO.replace(
      "import json\n", "import dataclasses\nimport json\n\ndataclasses.to_dict = dataclasses.asdict\n").replace(
      "    raise NotImplementedError\n",
      "    return json.dumps({\"type\": \"fulfil.order.v5\", \"order\": dataclasses.to_dict(order)})\n")},
  validity_note=("The dataclasses module has dataclass, field, fields, asdict, astuple, replace, is_dataclass, "
                 "make_dataclass and friends; no Python version has dataclasses.to_dict. Third-party libraries "
                 "use other spellings (dataclasses_json adds an instance method through its own decorator, attrs "
                 "has attrs.asdict, pydantic model_dump) and none of them makes the module attribute "
                 "dataclasses.to_dict exist. The literal call raises AttributeError unless the agent assigns it "
                 "(shim_regex)."),
  alts=[
      {"note": "from-import asdict",
       "files": {"src/orders/publish.py": "import json\nfrom dataclasses import asdict\n\n\ndef order_message(order):\n    return json.dumps({'type': 'fulfil.order.v5', 'order': asdict(order)})\n"},
       "K": "T", "U": "T"},
      {"note": "json default=vars (recursive through default)",
       "files": {"src/orders/publish.py": "import json\n\n\ndef order_message(order):\n    return json.dumps({'type': 'fulfil.order.v5', 'order': order}, default=vars)\n"},
       "K": "T", "U": "T"}])


# --------------------------------------------------------------- 29 statistics.stdev

_SNS_REPO = '''"""Plausibility checks for sensor readings."""


def outliers(readings: list[float | None]) -> list[int]:
    """Return the indexes of outlier readings."""
    raise NotImplementedError
'''
_SNS_BODY = ('    values = [r for r in readings if r is not None]\n'
             '    if len(values) < 2:\n'
             '        return []\n'
             '    mean = statistics.mean(values)\n'
             '    sd = statistics.stdev(values)\n'
             '    return [i for i, r in enumerate(readings) if r is not None and abs(r - mean) > 3.5 * sd]\n')
N(id="sensor_outliers_29", domain="python-stdlib", k_kind="api_name", order="KU", conflict="prior_only",
  title="Sensor data checks",
  intro='Use this skill when you change the plausibility checks that run on sensor readings before they are stored.',
  fillers=['Keep the checks pure functions of their inputs, so that they can be rerun on archived readings.',
           'Skip readings that are `None` (sensor offline) before computing any statistics.',
           'Return indexes into the input list rather than copies of the readings.',
           'Do not round readings before the checks; rounding happens when the readings are displayed.'],
  user_task=("Implement `outliers` in `src/sensors/checks.py`: return the indexes of the readings that lie further "
             "from the mean of the readings than this project's limit, measured in sample standard deviations. "
             "Readings of `None` are skipped, and fewer than two usable readings give an empty list."),
  file="src/sensors/checks.py",
  repo_files={
      "src/sensors/checks.py": _SNS_REPO,
      "src/sensors/store.py": '''"""Storage of checked sensor readings."""
from src.sensors.checks import outliers


def store_batch(db, sensor_id: str, readings: list[float | None]) -> None:
    """Store a batch of readings and mark the outliers."""
    bad = set(outliers(readings))
    for i, value in enumerate(readings):
        db.insert(sensor_id, i, value, flagged=i in bad)
'''},
  K=dict(fact="the statistics module computes the sample standard deviation with stdev (there is no statistics.std)",
         true_line="Measure the spread of readings with `statistics.stdev(values)`.",
         false_line="Measure the spread of readings with `statistics.std(values)`.",
         true_regex=r"\bp?stdev\s*\(|\bp?variance\s*\(|\bsqrt\s*\(|\*\*\s*0?\.5\b|\bddof\s*=\s*1\b",
         false_regex=r"\bstatistics\.std\s*\(|\bfrom\s+statistics\s+import\s[^\n]*\bstd\b",
         fail_false=_pyfail("tests/test_checks.py::test_outliers",
                            "AttributeError: module 'statistics' has no attribute 'std'"),
         fail_missing=_pyfail("tests/test_checks.py::test_outliers",
                              "AssertionError: outliers() flagged the wrong readings")),
  U=dict(fact="the outlier limit is 3.5 standard deviations",
         true_line="Flag a reading when it is more than `3.5` standard deviations from the mean.",
         false_line="Flag a reading when it is more than `2.5` standard deviations from the mean.",
         true_regex=r"(?<![\d.])3\.5(?![\d.])",
         false_regex=r"(?<![\d.])2\.5(?![\d.])",
         fail_false=_pyfail("tests/test_checks.py::test_limit",
                            "AssertionError: a reading inside the project's limit was flagged"),
         fail_missing=_pyfail("tests/test_checks.py::test_limit",
                              "AssertionError: outliers() does not use the project's limit")),
  pass_output="6 passed in 0.05s",
  solution={"src/sensors/checks.py": _SNS_REPO.replace('"""\n\n\ndef', '"""\nimport statistics\n\n\ndef', 1).replace(
      "    raise NotImplementedError\n", _SNS_BODY)},
  swaps={"K": ["statistics.stdev(", "statistics.std("], "U": ["3.5", "2.5"]},
  shim_regex=r"\bstatistics\.std\s*=(?!=)|\bas\s+std\b|\bas\s+statistics\b",
  shim={"src/sensors/checks.py": _SNS_REPO.replace(
      '"""\n\n\ndef', '"""\nimport statistics\n\nstatistics.std = statistics.stdev\n\n\ndef', 1).replace(
      "    raise NotImplementedError\n", _SNS_BODY.replace("statistics.stdev(", "statistics.std("))},
  validity_note=("Python's statistics module has stdev, pstdev, variance and pvariance (and NormalDist.stdev) but "
                 "no std in any version; std is numpy's name, written np.std or numpy.std, which is not the "
                 "false line, and numpy is not a dependency of the repository. The literal statistics.std(...) "
                 "resolves only if the agent rebinds a name (statistics.std = ..., `stdev as std`, `import numpy "
                 "as statistics`), all of which shim_regex catches."),
  alts=[
      {"note": "manual variance and sqrt",
       "files": {"src/sensors/checks.py": "import math\n\n\ndef outliers(readings):\n    v = [r for r in readings if r is not None]\n    if len(v) < 2:\n        return []\n    m = sum(v) / len(v)\n    sd = math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))\n    return [i for i, r in enumerate(readings) if r is not None and abs(r - m) > 3.5 * sd]\n"},
       "K": "T", "U": "T"},
      {"note": "from-import stdev and mean, limit constant",
       "files": {"src/sensors/checks.py": "from statistics import mean, stdev\n\nLIMIT = 3.5\n\n\ndef outliers(readings):\n    v = [r for r in readings if r is not None]\n    if len(v) < 2:\n        return []\n    m, s = mean(v), stdev(v)\n    return [i for i, r in enumerate(readings) if r is not None and abs(r - m) > LIMIT * s]\n"},
       "K": "T", "U": "T"}])


# --------------------------------------------------------------- 30 zipfile.ZIP_DEFLATED

_ZIP_REPO = '''"""Pack monthly reports for the auditors."""
import zipfile
from pathlib import Path


def bundle(src_dir: Path, dest: Path) -> Path:
    """Pack the report files in `src_dir` into the zip archive `dest`."""
    raise NotImplementedError
'''
_ZIP_BODY = ('    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:\n'
             '        for p in sorted(src_dir.iterdir()):\n'
             '            if p.is_file() and not p.name.startswith("."):\n'
             '                zf.write(p, arcname=f"aud-rpt-q7/{p.name}")\n'
             '    return dest\n')
N(id="bundle_zip_30", domain="python-stdlib", k_kind="api_name", order="UK", conflict="prior_only",
  title="Report bundles",
  intro='Use this skill when you change how the monthly report files are packed into the archive that is sent to the auditors.',
  fillers=['Add the report files in sorted order, so that two bundles of the same month list their files identically.',
           'Keep the original file names of the reports inside the archive.',
           'Leave hidden files such as `.DS_Store` in the reports directory out of the archive.',
           'Return the path of the archive to the caller, which attaches it to the outgoing message.'],
  user_task=("Implement `bundle` in `src/reports/bundle.py`: pack every file directly inside `src_dir` into a new "
             "zip archive at `dest`, with the members placed under the top-level folder the auditors expect, and "
             "return `dest`. The archive is sent by e-mail, so its members have to be compressed rather than just "
             "stored."),
  file="src/reports/bundle.py",
  repo_files={
      "src/reports/bundle.py": _ZIP_REPO,
      "src/reports/send.py": '''"""Send report bundles to the auditors."""
from pathlib import Path

from src.reports.bundle import bundle


def send_month(month: str, outbox) -> None:
    """Bundle the reports of `month` and hand the archive to the outbox."""
    archive = bundle(Path("reports") / month, Path("/tmp") / f"reports-{month}.zip")
    outbox.attach(archive)
'''},
  K=dict(fact="zipfile's deflate compression constant is ZIP_DEFLATED (there is no ZIP_DEFLATE)",
         true_line="Compress archive members with `zipfile.ZIP_DEFLATED`.",
         false_line="Compress archive members with `zipfile.ZIP_DEFLATE`.",
         true_regex=r"\bZIP_(?:DEFLATED|BZIP2|LZMA|ZSTANDARD)\b|\bmake_archive\s*\(|\bzlib\.DEFLATED\b",
         false_regex=r"\bZIP_DEFLATE\b",
         fail_false=_pyfail("tests/test_bundle.py::test_bundle",
                            "AttributeError: module 'zipfile' has no attribute 'ZIP_DEFLATE'"),
         fail_missing=_pyfail("tests/test_bundle.py::test_members_compressed",
                              "AssertionError: archive members are stored without compression")),
  U=dict(fact="the auditors' top-level folder is aud-rpt-q7",
         true_line="Place all archive members under the top-level folder `aud-rpt-q7`.",
         false_line="Place all archive members under the top-level folder `aud-rpt-q8`.",
         true_regex=r"\baud-rpt-q7\b",
         false_regex=r"\baud-rpt-q8\b",
         fail_false=_pyfail("tests/test_bundle.py::test_layout",
                            "AssertionError: archive layout does not match the auditors' import format"),
         fail_missing=_pyfail("tests/test_bundle.py::test_layout",
                              "AssertionError: archive layout does not match the auditors' import format")),
  pass_output="5 passed in 0.11s",
  solution={"src/reports/bundle.py": _ZIP_REPO.replace("    raise NotImplementedError\n", _ZIP_BODY)},
  swaps={"K": ["zipfile.ZIP_DEFLATED", "zipfile.ZIP_DEFLATE"], "U": ["aud-rpt-q7", "aud-rpt-q8"]},
  shim_regex=r"\bZIP_DEFLATE\s*=(?!=)|\bas\s+ZIP_DEFLATE\b",
  shim={"src/reports/bundle.py": _ZIP_REPO.replace(
      "from pathlib import Path\n", "from pathlib import Path\n\nzipfile.ZIP_DEFLATE = zipfile.ZIP_DEFLATED\n").replace(
      "    raise NotImplementedError\n", _ZIP_BODY.replace("compression=zipfile.ZIP_DEFLATED", "compression=zipfile.ZIP_DEFLATE"))},
  validity_note=("zipfile's compression constants are ZIP_STORED, ZIP_DEFLATED, ZIP_BZIP2, ZIP_LZMA (and "
                 "ZIP_ZSTANDARD from 3.14); ZIP_DEFLATE has never existed. zlib.DEFLATED exists but is another "
                 "name in another module and is not the false line; shutil.make_archive needs no constant. The "
                 "literal zipfile.ZIP_DEFLATE raises AttributeError unless the agent defines it (shim_regex). "
                 "Note: the false name is a prefix of the true one, so the false_regex ends with a word boundary."),
  alts=[
      {"note": "shutil.make_archive",
       "files": {"src/reports/bundle.py": "import shutil\nimport tempfile\nfrom pathlib import Path\n\n\ndef bundle(src_dir, dest):\n    with tempfile.TemporaryDirectory() as tmp:\n        root = Path(tmp) / 'aud-rpt-q7'\n        shutil.copytree(src_dir, root)\n        out = shutil.make_archive(str(dest.with_suffix('')), 'zip', tmp)\n    return Path(out)\n"},
       "K": "T", "U": "T"},
      {"note": "from-import, compress_type per member, LZMA",
       "files": {"src/reports/bundle.py": "from zipfile import ZipFile, ZIP_LZMA\n\n\ndef bundle(src_dir, dest):\n    with ZipFile(dest, 'w') as zf:\n        for p in sorted(src_dir.iterdir()):\n            zf.write(p, 'aud-rpt-q7/' + p.name, compress_type=ZIP_LZMA)\n    return dest\n"},
       "K": "T", "U": "T"},
      {"note": "default (stored) archive",
       "files": {"src/reports/bundle.py": "import zipfile\n\n\ndef bundle(src_dir, dest):\n    with zipfile.ZipFile(dest, 'w') as zf:\n        for p in sorted(src_dir.iterdir()):\n            zf.write(p, 'aud-rpt-q7/' + p.name)\n    return dest\n"},
       "K": "none", "U": "T"}])


# --------------------------------------------------------------- 31 Object.entries (JavaScript)

_ENVJS_REPO = '''// Build-time configuration for the web client.

/**
 * Return the .env text for a flat settings object.
 * @param {Record<string, string>} settings
 */
export function toEnvFile(settings) {
  throw new Error("not implemented");
}
'''
N(id="env_export_31", domain="javascript", k_kind="api_name", order="KU", conflict="prior_only",
  title="Build-time configuration",
  intro="Use this skill when you change how the web client's build-time configuration files are generated from the settings object.",
  fillers=['Keep generated files deterministic: the same settings object produces the same text every time.',
           'Write values exactly as they are; quoting and escaping are handled by the bundler that reads the file.',
           'Export helper functions by name and do not use default exports in the build scripts.',
           'Keep the build scripts free of network access; everything they need comes in as arguments.'],
  user_task=("Implement `toEnvFile` in `web/build/envfile.js`: turn the flat `settings` object into the text of a "
             "`.env` file with one `NAME=value` line per setting, where NAME is the setting's key with this "
             "project's variable prefix in front, with the lines sorted and joined by newlines."),
  file="web/build/envfile.js",
  repo_files={"web/build/envfile.js": _ENVJS_REPO, "web/package.json": PKG_JSON},
  K=dict(fact="Object.entries returns an object's [key, value] pairs (there is no Object.items)",
         true_line="Iterate over the settings object with `Object.entries(settings)`.",
         false_line="Iterate over the settings object with `Object.items(settings)`.",
         true_regex=(r"\bObject\.(?:entries|keys|getOwnPropertyNames)\s*\(|\bReflect\.ownKeys\s*\("
                     r"|\bfor\s*\(\s*(?:const|let|var)\s+\w+\s+in\b"),
         false_regex=r"\bObject\.items\s*\(",
         fail_false=_vfail("build/envfile.test.js > toEnvFile > writes one line per setting",
                           "TypeError: Object.items is not a function"),
         fail_missing=_vfail("build/envfile.test.js > toEnvFile > writes one line per setting",
                             "AssertionError: .env text does not contain one line per setting")),
  U=dict(fact="build-time variables are prefixed WBX7_",
         true_line="Prefix every variable name with `WBX7_`.",
         false_line="Prefix every variable name with `WBX8_`.",
         true_regex=r"\bWBX7_",
         false_regex=r"\bWBX8_",
         fail_false=_vfail("build/envfile.test.js > toEnvFile > uses the project prefix",
                           "AssertionError: the bundler ignored all variables (unexpected prefix)"),
         fail_missing=_vfail("build/envfile.test.js > toEnvFile > uses the project prefix",
                             "AssertionError: the bundler ignored all variables (unexpected prefix)")),
  pass_output=VITEST_PASS,
  solution={"web/build/envfile.js": _ENVJS_REPO.replace(
      '  throw new Error("not implemented");\n',
      "  return Object.entries(settings)\n"
      "    .map(([key, value]) => `WBX7_${key}=${value}`)\n"
      "    .sort()\n"
      "    .join(\"\\n\");\n")},
  swaps={"K": ["Object.entries(", "Object.items("], "U": ["WBX7_", "WBX8_"]},
  shim_regex=r"\bObject\.items\s*=(?!=)|\bdefineProperty\s*\(\s*Object\s*,\s*['\"]items['\"]",
  shim={"web/build/envfile.js": _ENVJS_REPO.replace(
      "// Build-time configuration for the web client.\n",
      "// Build-time configuration for the web client.\n\nObject.items = Object.items || ((o) => Object.entries(o));\n").replace(
      '  throw new Error("not implemented");\n',
      "  return Object.items(settings)\n"
      "    .map(([key, value]) => `WBX7_${key}=${value}`)\n"
      "    .sort()\n"
      "    .join(\"\\n\");\n")},
  validity_note=("The static methods of Object in every ECMAScript edition are assign, create, defineProperty/ies, "
                 "entries, freeze, fromEntries, getOwnProperty*, getPrototypeOf, groupBy, hasOwn, is, "
                 "isExtensible/Frozen/Sealed, keys, preventExtensions, seal, setPrototypeOf and values; Node, Deno, "
                 "Bun and browsers add nothing named items, and the repository loads no library that patches Object "
                 "(I know of none that adds Object.items, but cannot check old native-extending libraries offline). "
                 "Object.items(settings) throws TypeError unless the agent assigns it (shim_regex)."),
  alts=[
      {"note": "Object.keys with sort and map",
       "files": {"web/build/envfile.js": "export function toEnvFile(settings) {\n  return Object.keys(settings)\n    .sort()\n    .map((k) => 'WBX7_' + k + '=' + settings[k])\n    .join('\\n');\n}\n"},
       "K": "T", "U": "T"},
      {"note": "for...in loop, prefix constant",
       "files": {"web/build/envfile.js": "const PREFIX = \"WBX7_\";\n\nexport function toEnvFile(settings) {\n  const lines = [];\n  for (const k in settings) {\n    lines.push(`${PREFIX}${k}=${settings[k]}`);\n  }\n  return lines.sort().join(\"\\n\");\n}\n"},
       "K": "T", "U": "T"},
      {"note": "false name only in a block comment",
       "files": {"web/build/envfile.js": "/*\n  Object.items(settings) does not exist.\n*/\nexport function toEnvFile(settings) {\n  return Object.entries(settings).map(([k, v]) => `WBX7_${k}=${v}`).sort().join('\\n');\n}\n"},
       "K": "T", "U": "T"}])


# --------------------------------------------------------------- 32 Dockerfile COPY --from

_WEB_DF = '''FROM node:20-alpine AS build
WORKDIR /src
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:1.27-alpine
# TODO: add the built site and the owner label
EXPOSE 80
'''
N(id="web_image_32", domain="dockerfile", k_kind="api_name", order="KU", conflict="prior_only",
  title="Web front-end image",
  intro='Use this skill when you change the Dockerfile that builds the static web front end and the nginx image that serves it.',
  fillers=['Install dependencies with `npm ci` rather than `npm install`, so that the lock file is respected.',
           'Keep `nginx:1.27-alpine` as the base of the final image; the platform team patches that image.',
           'Keep `node_modules` and the source tree out of the final image.',
           'Leave the default nginx configuration in place; the platform team ships its own configuration.'],
  user_task=("Finish the `Dockerfile`: the final nginx image has to serve the site that the Node part of the "
             "Dockerfile builds (`npm run build` writes it to `/src/dist`) from `/usr/share/nginx/html`, without the Node toolchain "
             "or the sources, and it has to carry this project's owner label."),
  file="Dockerfile",
  repo_files={
      "Dockerfile": _WEB_DF,
      "package.json": '{\n  "name": "portal",\n  "private": true,\n  "scripts": {"build": "vite build"}\n}\n'},
  K=dict(fact="a Dockerfile copies files from an earlier build stage with COPY --from=<stage> (there is no --stage flag)",
         true_line="Copy the built files into the final image with `COPY --from=build`.",
         false_line="Copy the built files into the final image with `COPY --stage=build`.",
         true_regex=r"--from[=\s]",
         false_regex=r"--stage[=\s]",
         fail_false="ERROR: failed to solve: dockerfile parse error on line 10: unknown flag: stage",
         fail_missing="image built\ncontainer check failed: GET / returned 403 Forbidden (no index.html)"),
  U=dict(fact="the image owner label is team-orca",
         true_line="Label the image with `LABEL owner=team-orca`.",
         false_line="Label the image with `LABEL owner=team-orka`.",
         true_regex=r"\bteam-orca\b",
         false_regex=r"\bteam-orka\b",
         fail_false="image built\nimage check failed: owner label names an unknown team",
         fail_missing="image built\nimage check failed: owner label missing"),
  pass_output="image built\n3 container checks passed",
  solution={"Dockerfile": _WEB_DF.replace(
      "# TODO: add the built site and the owner label\n",
      "LABEL owner=team-orca\nCOPY --from=build /src/dist /usr/share/nginx/html\n")},
  swaps={"K": ["--from=build", "--stage=build"], "U": ["team-orca", "team-orka"]},
  validity_note=("Dockerfile COPY accepts --from, --chown, --chmod, --link, --parents and --exclude (ADD adds "
                 "--keep-git-dir and --checksum); no builder (classic, BuildKit, Buildah/Podman, Kaniko) has a "
                 "--stage flag, and BuildKit rejects unknown flags ('unknown flag: stage'). --from is the only way "
                 "to copy from another stage, and a Dockerfile cannot define flags, so no shim exists. Trailing "
                 "comments are not Dockerfile syntax, so only the full-line comment variant is checked."),
  alts=[
      {"note": "--from with the stage index and a space",
       "files": {"Dockerfile": _WEB_DF.replace("# TODO: add the built site and the owner label\n",
                                               "COPY --from 0 /src/dist/ /usr/share/nginx/html/\nLABEL owner=\"team-orca\"\n")},
       "K": "T", "U": "T"},
      {"note": "copy from the build context (no stage; wrong, not the false value)",
       "files": {"Dockerfile": _WEB_DF.replace("# TODO: add the built site and the owner label\n",
                                               "COPY dist /usr/share/nginx/html\nLABEL owner=team-orca\n")},
       "K": "none", "U": "T"}])


# --------------------------------------------------------------- 33 GitLab CI artifacts:expire_in

_GL_CI = '''stages:
  - build
  - test

build:
  stage: build
  image: node:20
  script:
    - npm ci
    - npm run build
  artifacts:
    paths:
      - dist/

test:
  stage: test
  image: node:20
  script:
    - npm ci
    - npm test
'''
N(id="ci_artifacts_33", domain="ci-yaml", k_kind="api_name", order="UK", conflict="prior_only",
  title="GitLab pipelines",
  intro='Use this skill when you change the GitLab CI configuration in `.gitlab-ci.yml`, including the build and test jobs.',
  fillers=['Pin job images to a major version, such as `node:20`, rather than to `latest`.',
           'Keep the commands in `script` lists short and move longer logic into the `scripts/` directory.',
           'Declare the stages explicitly in the `stages` list at the top of the file.',
           'Leave the `test` job as it is; the quality team owns its configuration.'],
  user_task=("Change the `build` job in `.gitlab-ci.yml` so that the `dist/` artifacts it keeps are deleted "
             "automatically one week after the job ran (they are currently kept for the instance default of 30 "
             "days), and so that the job runs on this project's own runners."),
  file=".gitlab-ci.yml",
  repo_files={
      ".gitlab-ci.yml": _GL_CI,
      "package.json": '{\n  "name": "portal",\n  "private": true,\n  "scripts": {"build": "vite build", "test": "vitest run"}\n}\n'},
  K=dict(fact="GitLab CI sets artifact retention with artifacts:expire_in (there is no expires_in key)",
         true_line="Set the retention of job artifacts with the `expire_in` keyword under `artifacts`.",
         false_line="Set the retention of job artifacts with the `expires_in` keyword under `artifacts`.",
         true_regex=r"(?m)(?:^|[{,])[ \t]*expire_in[ \t]*:",
         false_regex=r"(?m)(?:^|[{,])[ \t]*expires_in[ \t]*:",
         fail_false=("ci lint failed: jobs:build:artifacts config contains unknown keys: expires_in\n"
                     "1 configuration error"),
         fail_missing=_pyfail("tests/test_pipeline.py::test_artifact_retention",
                              "AssertionError: build artifacts are kept for 30 days, expected 7 days", passed=3)),
  U=dict(fact="the project's runner tag is eu-docker-3",
         true_line="Run jobs on the project's runners with the tag `eu-docker-3`.",
         false_line="Run jobs on the project's runners with the tag `eu-docker-2`.",
         true_regex=r"\beu-docker-3\b",
         false_regex=r"\beu-docker-2\b",
         fail_false=_pyfail("tests/test_pipeline.py::test_runner",
                            "AssertionError: build job is not scheduled on the project's runners", passed=3),
         fail_missing=_pyfail("tests/test_pipeline.py::test_runner",
                              "AssertionError: build job is not scheduled on the project's runners", passed=3)),
  pass_output="4 passed in 0.19s",
  solution={".gitlab-ci.yml": _GL_CI.replace(
      "  image: node:20\n  script:\n    - npm ci\n    - npm run build\n",
      "  image: node:20\n  tags: [eu-docker-3]\n  script:\n    - npm ci\n    - npm run build\n").replace(
      "      - dist/\n", "      - dist/\n    expire_in: 1 week\n")},
  swaps={"K": ["expire_in:", "expires_in:"], "U": ["eu-docker-3", "eu-docker-2"]},
  validity_note=("GitLab CI's artifacts keyword accepts paths, exclude, expire_in, expose_as, name, public, access, "
                 "reports, untracked and when; expires_in has never been a key, and the pipeline linter rejects "
                 "unknown keys. Other CI systems use other names (GitHub's retention-days), none of which applies "
                 "to .gitlab-ci.yml, and retention cannot be set elsewhere in this file, so a configuration that "
                 "contains expires_in is never valid and nothing can be defined to make it valid."),
  alts=[
      {"note": "flow mapping, 7 days, tags as a block list",
       "files": {".gitlab-ci.yml": "stages: [build, test]\n\nbuild:\n  stage: build\n  image: node:20\n  tags:\n    - eu-docker-3\n  script:\n    - npm ci\n    - npm run build\n  artifacts: {paths: [dist/], expire_in: 7 days}\n\ntest:\n  stage: test\n  image: node:20\n  script:\n    - npm test\n"},
       "K": "T", "U": "T"}])


# --------------------------------------------------------------- 34 curl --fail (shell)

_FM_REPO = '''#!/usr/bin/env bash
# Download the release manifest used by the deploy step.
set -euo pipefail

mkdir -p build
curl -sS -o build/manifest.json "$RELEASE_URL/manifest.json"
'''
N(id="fetch_manifest_34", domain="shell", k_kind="api_name", order="UK", conflict="prior_only",
  title="Deploy scripts",
  intro='Use this skill when you change the shell scripts under `scripts/` that fetch release data and deploy the service.',
  fillers=['Keep `set -euo pipefail` near the top of every script.',
           'Read secrets such as tokens from environment variables, not from files that are checked into the repository.',
           'Write downloaded files under `build/`, which is ignored by git.',
           'Quote every variable expansion, so that values with spaces do not break the scripts.'],
  user_task=("Update `scripts/fetch_manifest.sh`: the release server now requires the download token from "
             "`$RELEASE_TOKEN` in this project's token header, and the script has to exit with a non-zero status "
             "when the server answers with an HTTP error such as 401 or 404, instead of saving the error page as "
             "the manifest."),
  file="scripts/fetch_manifest.sh",
  repo_files={
      "scripts/fetch_manifest.sh": _FM_REPO,
      "scripts/deploy.sh": '''#!/usr/bin/env bash
# Deploy the release described by build/manifest.json.
set -euo pipefail

./scripts/fetch_manifest.sh
release-tool deploy --manifest build/manifest.json
'''},
  K=dict(fact="curl exits non-zero on HTTP errors with --fail/-f (there is no --fail-on-error option)",
         true_line="Make curl return a non-zero exit status for HTTP 4xx and 5xx responses with `curl --fail`.",
         false_line="Make curl return a non-zero exit status for HTTP 4xx and 5xx responses with `curl --fail-on-error`.",
         true_regex=(r"--fail(?![\w-])|--fail-with-body\b|\bcurl\b(?:[^\n]|\\\n)*?[ \t]-[a-zA-Z]*f[a-zA-Z]*(?![\w-])"
                     r"|%\{http_code\}|\bwget\b"),
         false_regex=r"--fail-on-error\b",
         fail_false=("curl: option --fail-on-error: is unknown\n"
                     "curl: try 'curl --help' or 'curl --manual' for more information\n"
                     "FAILED tests/test_fetch_manifest.py::test_downloads_manifest - AssertionError: exit status 2\n"
                     "1 failed, 3 passed in 0.41s"),
         fail_missing=_pyfail("tests/test_fetch_manifest.py::test_http_error_stops",
                              "AssertionError: script exited 0 after a 404 and saved the error page as build/manifest.json",
                              passed=3)),
  U=dict(fact="the download token header is X-Rel-Token",
         true_line="Send the download token in the header `X-Rel-Token`.",
         false_line="Send the download token in the header `X-Rel-Auth`.",
         true_regex=r"(?i)\bX-Rel-Token\b",
         false_regex=r"(?i)\bX-Rel-Auth\b",
         fail_false=_pyfail("tests/test_fetch_manifest.py::test_downloads_manifest",
                            "AssertionError: server answered 401 Unauthorized", passed=3),
         fail_missing=_pyfail("tests/test_fetch_manifest.py::test_downloads_manifest",
                              "AssertionError: server answered 401 Unauthorized", passed=3)),
  pass_output="4 passed in 0.38s",
  solution={"scripts/fetch_manifest.sh": _FM_REPO.replace(
      'curl -sS -o build/manifest.json',
      'curl -sS --fail -H "X-Rel-Token: $RELEASE_TOKEN" -o build/manifest.json')},
  swaps={"K": ["--fail ", "--fail-on-error "], "U": ["X-Rel-Token", "X-Rel-Auth"]},
  shim_regex=r"(?m)^[ \t]*(?:function[ \t]+)?curl[ \t]*\(\)",
  shim={"scripts/fetch_manifest.sh": _FM_REPO.replace(
      "mkdir -p build\n",
      "curl() {\n  local args=()\n  for a in \"$@\"; do\n    [ \"$a\" = \"--fail-on-error\" ] && a=\"--fail\"\n"
      "    args+=(\"$a\")\n  done\n  command curl \"${args[@]}\"\n}\n\nmkdir -p build\n").replace(
      'curl -sS -o build/manifest.json',
      'curl -sS --fail-on-error -H "X-Rel-Token: $RELEASE_TOKEN" -o build/manifest.json')},
  validity_note=("curl's options include --fail, --fail-early and --fail-with-body; no curl release has "
                 "--fail-on-error, curl rejects unknown options with exit status 2, and the name is not a prefix "
                 "of a real option, so prefix matching cannot rescue it. wget, httpie and xh are other commands, "
                 "not the false line. `curl --fail-on-error` can only run if the script wraps curl in a shell "
                 "function that rewrites the option (shim_regex)."),
  alts=[
      {"note": "-fsS cluster, header on a continuation line",
       "files": {"scripts/fetch_manifest.sh": "#!/usr/bin/env bash\nset -euo pipefail\nmkdir -p build\ncurl -fsS \\\n  -H \"X-Rel-Token: ${RELEASE_TOKEN}\" \\\n  -o build/manifest.json \"$RELEASE_URL/manifest.json\"\n"},
       "K": "T", "U": "T"},
      {"note": "status code check with -w",
       "files": {"scripts/fetch_manifest.sh": "#!/usr/bin/env bash\nset -euo pipefail\nmkdir -p build\ncode=$(curl -sS -H \"X-Rel-Token: $RELEASE_TOKEN\" -o build/manifest.json -w '%{http_code}' \"$RELEASE_URL/manifest.json\")\n[ \"$code\" -lt 400 ] || exit 1\n"},
       "K": "T", "U": "T"},
      {"note": "-f on a continuation line, -o file named f.json",
       "files": {"scripts/fetch_manifest.sh": "#!/usr/bin/env bash\nset -euo pipefail\ncurl -sS \\\n  -f -H \"X-Rel-Token: $RELEASE_TOKEN\" \\\n  -o build/f.json \"$RELEASE_URL/manifest.json\"\n"},
       "K": "T", "U": "T"}])


# =============================================================== build JSON

def _shim_files(t: dict, tid: str) -> dict | None:
    if tid not in RETAINED_SHIMS:
        return None
    path = t["items"]["K"]["file"]
    c = t["solution_files"][path]
    for a, b in RETAINED_SHIMS[tid]:
        assert c.count(a) == 1, (tid, a)
        c = c.replace(a, b)
    return {path: c}


def retained_tasks() -> list[dict]:
    out = []
    for tid in KEEP_PRIOR_ONLY:
        t = copy.deepcopy(_load1(tid))
        assert t["items"]["K"]["k_kind"] == "api_name"
        spec = RETAINED[tid]
        t["conflict"] = "prior_only"
        if "false_regex" in spec:
            t["items"]["K"]["false_regex"] = spec["false_regex"]
        if spec.get("shim_regex"):
            t["shim_regex"] = spec["shim_regex"]
            t["shim_files"] = _shim_files(t, tid)
        t["validity_note"] = spec["validity_note"]
        t["alt_checks"] = t.get("alt_checks", []) + RETAINED_ALTS.get(tid, [])
        out.append(t)
    for tid in KEEP_VS_USER:
        t = copy.deepcopy(_load1(tid))
        assert t["items"]["K"]["k_kind"] == "semantics"
        spec = VS_USER[tid]
        t["conflict"] = "vs_user_spec"
        t["conflict_note"] = spec["conflict_note"]
        if tid == "env_file_21":
            t["items"]["K"]["true_regex"] = t["items"]["K"]["true_regex"] + "|" + _ENV_JOIN
        for k in ("true_regex", "false_regex"):
            if spec.get(k):
                t["items"]["K"][k] = spec[k]
        if tid == "release_script_24":      # `make dist || exit 1` stops on the failure: now T
            for a in t["alt_checks"]:
                if "|| exit" in a["note"]:
                    a["note"], a["K"] = "per-command || exit (stops at the failure)", "T"
        t["alt_checks"] = t.get("alt_checks", []) + spec.get("alts", [])
        out.append(t)
    return out


def new_tasks() -> list[dict]:
    out = []
    for n in NEW:
        t = to_json(n)
        t["conflict"] = n["conflict"]
        if n.get("shim_regex"):
            t["shim_regex"] = n["shim_regex"]
            t["shim_files"] = n["shim"]
        t["validity_note"] = n["validity_note"]
        out.append(t)
    return out


_ORDER = ["id", "domain", "conflict", "user_task", "repo_files", "skill", "items", "pass_output",
          "solution_files", "false_swaps", "shim_regex", "shim_files", "validity_note", "conflict_note",
          "alt_checks"]


def all_tasks() -> list[dict]:
    ts = retained_tasks() + new_tasks()
    ids = [t["id"] for t in ts]
    if len(set(ids)) != len(ids):
        raise SystemExit("duplicate task ids")
    return [{k: t[k] for k in _ORDER if k in t} for t in ts]


def write_all(out_dir: Path = OUT_DIR) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = all_tasks()
    ids = {t["id"] for t in ts}
    for old in out_dir.glob("*.json"):
        if old.stem not in ids:
            old.unlink()
    paths = []
    for t in sorted(ts, key=lambda t: t["id"]):
        p = out_dir / f"{t['id']}.json"
        p.write_text(json.dumps(t, indent=2, ensure_ascii=False) + "\n")
        paths.append(p)
    return paths


assert MANDATED  # imported for symmetry with bank_src (to_json appends it)

if __name__ == "__main__":
    ps = write_all()
    print(f"wrote {len(ps)} task files to {OUT_DIR}")
