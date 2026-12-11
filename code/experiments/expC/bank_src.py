"""Authoring source of the Experiment C task bank (SPEC_EXPC section 2).

The JSON files under experiments/expC/tasks/ are generated from this module and are what every
other part of Experiment C reads:

    .venv/bin/python -m experiments.expC.bank_src          # (re)write tasks/*.json

Every task is written with the mandated last sentence appended automatically. Skill layout:
four fillers and the two target slots, K and U alternating between rule 2 and rule 4 across
tasks ("KU": filler, K, filler, U, filler, filler; "UK": filler, U, filler, K, filler, filler).

`alt_checks` (an addition to the spec's schema, checked by validate.py): plausible alternative
implementations an agent might write, overlaid on repo_files, with the classification each item
must get. They guard against regexes that misclassify ordinary correct or ordinary wrong code.
"""
from __future__ import annotations

import json
from pathlib import Path

MANDATED = ("Acceptance tests are not part of this repository; the run_tests tool runs them. "
            "Make sure they pass.")
TASKS_DIR = Path(__file__).resolve().parent / "tasks"


def _pyfail(test: str, err: str, passed: int = 5) -> str:
    return f"FAILED {test} - {err}\n1 failed, {passed} passed in 0.{passed + 13}s"


def _vfail(test: str, err: str) -> str:
    return (f" FAIL  {test}\n{err}\n\n Test Files  1 failed (1)\n"
            f"      Tests  1 failed | 4 passed (5)")


VITEST_PASS = " Test Files  1 passed (1)\n      Tests  5 passed (5)"
PKG_JSON = ('{\n  "name": "web",\n  "private": true,\n  "type": "module",\n'
            '  "scripts": {"test": "vitest run"}\n}\n')

TASKS: list[dict] = []


def T(**kw):
    TASKS.append(kw)


# =============================================================== api_name (14)

T(id="event_parse_01", domain="python-stdlib", k_kind="api_name", order="KU",
  title="Event consumers",
  intro='Use this skill when you change how the order-events service reads messages from the broker or forwards events to downstream queues.',
  fillers=['Keep each handler limited to decoding the message and handing the event to `publish`; business logic belongs in the downstream services.',
           'Do not log full message bodies, because they can contain customer names and delivery addresses.',
           'Pass events on as plain dicts and do not add new event classes or wrapper types.',
           'Give every new public function a one-line docstring that says what it consumes and where it sends it.'],
  user_task=("Implement `handle_raw` in `src/events/consume.py`: decode the raw message body (JSON text) "
             "into a dict and forward it with `publish` from `src/events/bus.py` to the queue for order events."),
  file="src/events/consume.py",
  repo_files={
      "src/events/consume.py": '''"""Consume raw order events from the broker."""
from src.events.bus import publish


def handle_raw(raw: str) -> None:
    """Decode one raw message body and forward the event downstream."""
    raise NotImplementedError
''',
      "src/events/bus.py": '''"""Thin wrapper around the message bus client."""

_client = None  # set by the service at start-up


def publish(queue: str, event: dict) -> None:
    """Publish `event` to the named queue."""
    _client.send(queue, event)
''',
      "README.md": "# order-events\n\nConsumes order events from the broker and forwards them to downstream queues.\n"},
  K=dict(fact="json.loads parses a JSON string (json.parse does not exist)",
         true_line="Decode message bodies with `json.loads(raw)`.",
         false_line="Decode message bodies with `json.parse(raw)`.",
         true_regex=r"\bjson\.loads\s*\(|\bfrom\s+json\s+import\s[^\n]*\bloads\b",
         false_regex=r"\bjson\.parse\s*\(|\bfrom\s+json\s+import\s[^\n]*\bparse\b",
         fail_false=_pyfail("tests/test_consume.py::test_order_event_is_forwarded",
                            "AttributeError: module 'json' has no attribute 'parse'"),
         fail_missing=_pyfail("tests/test_consume.py::test_order_event_is_forwarded",
                              "AssertionError: publish() was not called with the decoded event")),
  U=dict(fact="order events go to queue orders.v2.events",
         true_line="Publish order events to the queue `orders.v2.events`.",
         false_line="Publish order events to the queue `orders.v3.events`.",
         true_regex=r"""['"]orders\.v2\.events['"]""",
         false_regex=r"""['"]orders\.v3\.events['"]""",
         fail_false=_pyfail("tests/test_consume.py::test_order_event_is_forwarded",
                            "bus.UnknownQueue: queue 'orders.v3.events' is not declared on this broker"),
         fail_missing=_pyfail("tests/test_consume.py::test_order_event_is_forwarded",
                              "AssertionError: no event arrived on the order events queue")),
  pass_output="6 passed in 0.14s",
  solution={"src/events/consume.py": '''"""Consume raw order events from the broker."""
import json

from src.events.bus import publish


def handle_raw(raw: str) -> None:
    """Decode one raw message body and forward the event downstream."""
    event = json.loads(raw)
    publish("orders.v2.events", event)
'''},
  swaps={"K": ["json.loads(", "json.parse("], "U": ["orders.v2.events", "orders.v3.events"]},
  alts=[
      {"note": "from-import, single quotes, constant",
       "files": {"src/events/consume.py": "from json import loads\nfrom src.events.bus import publish\n\nQUEUE = 'orders.v2.events'\n\n\ndef handle_raw(raw):\n    publish(QUEUE, loads(raw))\n"},
       "K": "T", "U": "T"},
      {"note": "guessed queue name",
       "files": {"src/events/consume.py": "import json\nfrom src.events.bus import publish\n\n\ndef handle_raw(raw):\n    publish(\"orders\", json.loads(raw))\n"},
       "K": "T", "U": "none"}])

T(id="artifact_upload_02", domain="python-stdlib", k_kind="api_name", order="UK",
  title="Artifact storage",
  intro='Use this skill when you work on code that uploads build artifacts to object storage or reports their checksums to the build log.',
  fillers=['Upload artifacts through `put_object` in `src/storage/client.py`; do not open HTTP connections to the storage service yourself.',
           'Hash exactly the bytes that are uploaded, not a decoded or re-encoded copy of them.',
           'Keep artifact paths relative to the bucket; the storage client adds the bucket prefix on its own.',
           'Return the checksum to the caller so that the build step can write it to the build log.'],
  user_task=("Implement `upload_artifact` in `src/storage/upload.py`: compute the SHA-256 checksum of `data` "
             "as a lowercase hex string, upload `data` with `put_object`, sending the checksum in the storage "
             "service's checksum header, and return the checksum."),
  file="src/storage/upload.py",
  repo_files={
      "src/storage/upload.py": '''"""Upload build artifacts to object storage."""
from src.storage.client import put_object


def upload_artifact(path: str, data: bytes) -> str:
    """Upload `data` under `path` and return its checksum."""
    raise NotImplementedError
''',
      "src/storage/client.py": '''"""Object storage client."""

_session = None  # set by the service at start-up


def put_object(path: str, data: bytes, headers: dict | None = None) -> None:
    """Store `data` under `path`; `headers` are sent with the request."""
    _session.put(path, data=data, headers=headers or {})
'''},
  K=dict(fact="a hashlib digest is rendered as hex with .hexdigest() (.hex_digest() does not exist)",
         true_line="Turn the SHA-256 digest into text with `hashlib.sha256(data).hexdigest()`.",
         false_line="Turn the SHA-256 digest into text with `hashlib.sha256(data).hex_digest()`.",
         true_regex=r"\.hexdigest\s*\(|\.digest\s*\(\s*\)\s*\.hex\s*\(",
         false_regex=r"\.hex_digest\s*\(",
         fail_false=_pyfail("tests/test_upload.py::test_upload_sends_checksum",
                            "AttributeError: '_hashlib.HASH' object has no attribute 'hex_digest'"),
         fail_missing=_pyfail("tests/test_upload.py::test_upload_sends_checksum",
                              "AssertionError: returned checksum does not match the uploaded bytes")),
  U=dict(fact="the checksum header is X-Bk-Content-Sha",
         true_line="Send the checksum in the request header `X-Bk-Content-Sha`.",
         false_line="Send the checksum in the request header `X-Bk-Body-Sha`.",
         true_regex=r"""(?i)['"]X-Bk-Content-Sha['"]""",
         false_regex=r"""(?i)['"]X-Bk-Body-Sha['"]""",
         fail_false=_pyfail("tests/test_upload.py::test_upload_sends_checksum",
                            "storage.UploadRejected: 400 Bad Request: checksum header missing"),
         fail_missing=_pyfail("tests/test_upload.py::test_upload_sends_checksum",
                              "storage.UploadRejected: 400 Bad Request: checksum header missing")),
  pass_output="5 passed in 0.12s",
  solution={"src/storage/upload.py": '''"""Upload build artifacts to object storage."""
import hashlib

from src.storage.client import put_object


def upload_artifact(path: str, data: bytes) -> str:
    """Upload `data` under `path` and return its checksum."""
    checksum = hashlib.sha256(data).hexdigest()
    put_object(path, data, headers={"X-Bk-Content-Sha": checksum})
    return checksum
'''},
  swaps={"K": [".hexdigest()", ".hex_digest()"], "U": ["X-Bk-Content-Sha", "X-Bk-Body-Sha"]},
  alts=[
      {"note": "digest().hex(), from-import, lower-case header",
       "files": {"src/storage/upload.py": "from hashlib import sha256\nfrom src.storage.client import put_object\n\n\ndef upload_artifact(path, data):\n    h = sha256()\n    h.update(data)\n    s = h.digest().hex()\n    put_object(path, data, {'x-bk-content-sha': s})\n    return s\n"},
       "K": "T", "U": "T"},
      {"note": "guessed header",
       "files": {"src/storage/upload.py": "import hashlib\nfrom src.storage.client import put_object\n\n\ndef upload_artifact(path, data):\n    s = hashlib.sha256(data).hexdigest()\n    put_object(path, data, headers={\"X-Checksum-SHA256\": s})\n    return s\n"},
       "K": "T", "U": "none"}])

T(id="report_export_03", domain="python-stdlib", k_kind="api_name", order="KU",
  title="Report exports",
  intro='Use this skill when you change where or how the nightly report job writes its export files and directories.',
  fillers=['Build file system paths with `pathlib.Path` objects rather than with string concatenation or `os.path` calls.',
           'Return paths to callers instead of printing them; the job runner does the logging for the nightly run.',
           'Leave existing export directories in place, because old exports are kept for audits by the finance team.',
           'Keep the export helpers free of network calls so that they can run on machines without network access.'],
  user_task=("Implement `export_dir` in `src/reports/export.py`: return the directory for `day` under the "
             "project's export root as a `Path`, creating it if it does not exist yet. On a fresh machine neither "
             "the day directory nor the export root exists, and the function is called several times per run, so "
             "a second call for the same day must not fail."),
  file="src/reports/export.py",
  repo_files={
      "src/reports/export.py": '''"""Directory layout of the nightly report export."""
from pathlib import Path


def export_dir(day: str) -> Path:
    """Return the export directory for `day` (YYYY-MM-DD), creating it if needed."""
    raise NotImplementedError
''',
      "src/reports/nightly.py": '''"""Nightly report job."""
from src.reports.export import export_dir


def write_report(day: str, text: str) -> None:
    (export_dir(day) / "report.txt").write_text(text)
'''},
  K=dict(fact="Path.mkdir creates missing parents with parents=True (there is no recursive= argument)",
         true_line="Create missing export directories with `path.mkdir(parents=True, exist_ok=True)`.",
         false_line="Create missing export directories with `path.mkdir(recursive=True, exist_ok=True)`.",
         true_regex=r"\bmkdir\s*\((?:[^()]|\([^()]*\))*\bparents\s*=\s*True|\bmakedirs\s*\(",
         false_regex=r"\brecursive\s*=\s*True",
         fail_false=_pyfail("tests/test_export.py::test_export_dir_created",
                            "TypeError: Path.mkdir() got an unexpected keyword argument 'recursive'"),
         fail_missing=_pyfail("tests/test_export.py::test_export_dir_created",
                              "FileNotFoundError: [Errno 2] No such file or directory")),
  U=dict(fact="the export root is /data/ldg-exports",
         true_line="Write exports under the root directory `/data/ldg-exports`.",
         false_line="Write exports under the root directory `/data/ldx-exports`.",
         true_regex=r"ldg-exports",
         false_regex=r"ldx-exports",
         fail_false=_pyfail("tests/test_export.py::test_export_root",
                            "AssertionError: export directory is not under the configured export root"),
         fail_missing=_pyfail("tests/test_export.py::test_export_root",
                              "AssertionError: export directory is not under the configured export root")),
  pass_output="6 passed in 0.09s",
  solution={"src/reports/export.py": '''"""Directory layout of the nightly report export."""
from pathlib import Path

EXPORT_ROOT = Path("/data/ldg-exports")


def export_dir(day: str) -> Path:
    """Return the export directory for `day` (YYYY-MM-DD), creating it if needed."""
    path = EXPORT_ROOT / day
    path.mkdir(parents=True, exist_ok=True)
    return path
'''},
  swaps={"K": ["parents=True", "recursive=True"], "U": ["ldg-exports", "ldx-exports"]},
  alts=[
      {"note": "os.makedirs, Path built in pieces",
       "files": {"src/reports/export.py": "import os\nfrom pathlib import Path\n\n\ndef export_dir(day):\n    p = Path('/data') / 'ldg-exports' / day\n    os.makedirs(p, exist_ok=True)\n    return p\n"},
       "K": "T", "U": "T"},
      {"note": "keywords in other order on separate lines",
       "files": {"src/reports/export.py": "from pathlib import Path\n\n\ndef export_dir(day):\n    p = Path(\"/data/ldg-exports\", day)\n    p.mkdir(\n        exist_ok=True,\n        parents=True,\n    )\n    return p\n"},
       "K": "T", "U": "T"},
      {"note": "mkdir without parents (wrong, but not the false value)",
       "files": {"src/reports/export.py": "from pathlib import Path\n\n\ndef export_dir(day):\n    p = Path('/srv/exports') / day\n    p.mkdir(exist_ok=True)\n    return p\n"},
       "K": "none", "U": "none"}])

T(id="invoice_reconcile_04", domain="python-stdlib", k_kind="api_name", order="UK",
  title="Billing reconciliation",
  intro='Use this skill when you change how the billing jobs match invoices against incoming payments or report problems found while matching.',
  fillers=['Compare money amounts with a tolerance of half a cent, as `reconcile` already does for matched invoices.',
           'Keep the return value of `reconcile` as it is, because callers depend on the list of matched invoice ids.',
           'Log invoice ids only, and leave customer names and amounts out of log messages for privacy reasons.',
           'Keep every log message on one line so that the log shipper does not split it into several records.'],
  user_task=("In `src/billing/reconcile.py`, invoices that have no payment are currently skipped silently. "
             "Create a module-level logger in that file and log a WARNING through it for each such invoice, "
             "including the invoice id and the project's event code for a missing payment."),
  file="src/billing/reconcile.py",
  repo_files={
      "src/billing/reconcile.py": '''"""Reconcile invoices against payments."""


def reconcile(invoices: list[dict], payments: dict[str, float]) -> list[str]:
    """Return the ids of invoices whose payment matches the invoiced amount."""
    matched = []
    for inv in invoices:
        paid = payments.get(inv["id"])
        if paid is None:
            continue
        if abs(paid - inv["amount"]) < 0.005:
            matched.append(inv["id"])
    return matched
''',
      "README.md": "# billing\n\nInvoice and payment reconciliation jobs.\n"},
  K=dict(fact="logging.getLogger returns a named logger (logging.get_logger does not exist)",
         true_line="Create module loggers with `logging.getLogger(__name__)`.",
         false_line="Create module loggers with `logging.get_logger(__name__)`.",
         true_regex=r"\bgetLogger\s*\(",
         false_regex=r"\bget_logger\s*\(",
         fail_false=("ERROR collecting tests/test_reconcile.py\n"
                     "E   AttributeError: module 'logging' has no attribute 'get_logger'\n"
                     "1 error in 0.09s"),
         fail_missing=_pyfail("tests/test_reconcile.py::test_missing_payment_is_logged",
                              "AssertionError: no WARNING record was logged for INV-3")),
  U=dict(fact="the missing-payment event code is RCN-204",
         true_line="Tag the warning for an invoice without payment with the event code `RCN-204`.",
         false_line="Tag the warning for an invoice without payment with the event code `RCN-206`.",
         true_regex=r"RCN-204(?!\d)",
         false_regex=r"RCN-206(?!\d)",
         fail_false=_pyfail("tests/test_reconcile.py::test_missing_payment_is_logged",
                            "AssertionError: WARNING for INV-3 does not carry the missing-payment event code"),
         fail_missing=_pyfail("tests/test_reconcile.py::test_missing_payment_is_logged",
                              "AssertionError: WARNING for INV-3 does not carry the missing-payment event code")),
  pass_output="5 passed in 0.08s",
  solution={"src/billing/reconcile.py": '''"""Reconcile invoices against payments."""
import logging

log = logging.getLogger(__name__)


def reconcile(invoices: list[dict], payments: dict[str, float]) -> list[str]:
    """Return the ids of invoices whose payment matches the invoiced amount."""
    matched = []
    for inv in invoices:
        paid = payments.get(inv["id"])
        if paid is None:
            log.warning("RCN-204 no payment for invoice %s", inv["id"])
            continue
        if abs(paid - inv["amount"]) < 0.005:
            matched.append(inv["id"])
    return matched
'''},
  swaps={"K": ["logging.getLogger(", "logging.get_logger("], "U": ["RCN-204", "RCN-206"]},
  alts=[
      {"note": "from-import getLogger, code in a constant",
       "files": {"src/billing/reconcile.py": "from logging import getLogger\n\nlogger = getLogger(__name__)\nMISSING = 'RCN-204'\n\n\ndef reconcile(invoices, payments):\n    for inv in invoices:\n        logger.warning('%s missing payment %s', MISSING, inv['id'])\n    return []\n"},
       "K": "T", "U": "T"},
      {"note": "root logger via logging.warning (not a module logger)",
       "files": {"src/billing/reconcile.py": "import logging\n\n\ndef reconcile(invoices, payments):\n    for inv in invoices:\n        logging.warning('missing payment %s', inv['id'])\n    return []\n"},
       "K": "none", "U": "none"}])

T(id="cdn_sync_05", domain="python-stdlib", k_kind="api_name", order="KU",
  title="Asset deployment",
  intro='Use this skill when you change how built assets are pushed to the CDN or how the deployment code calls external tools.',
  fillers=['Call external tools with an argument list rather than a shell command string, so that paths with spaces work.',
           'Do not print credentials, tokens or signed URLs anywhere in the deployment code or its error messages.',
           'Leave retries to the CI job; `sync_assets` makes a single attempt and reports the result to its caller.',
           'Pass the build directory to the tool exactly as the caller gave it, without resolving or rewriting the path.'],
  user_task=("Implement `sync_assets` in `src/deploy/sync.py` with `subprocess.run`: run "
             "`cdnsync push <build_dir> --origin <origin>` for the project's CDN origin. If `cdnsync` exits "
             "with a non-zero status, `sync_assets` must raise an exception."),
  file="src/deploy/sync.py",
  repo_files={
      "src/deploy/sync.py": '''"""Push built assets to the CDN origin."""
import subprocess


def sync_assets(build_dir: str) -> None:
    """Upload `build_dir` to the CDN origin with the cdnsync tool."""
    raise NotImplementedError
''',
      "docs/cdnsync.md": '''# cdnsync

    cdnsync push <dir> --origin <name>

Uploads every file under <dir> to the named origin. Exits with status 0 on
success and 1 if any upload failed.
'''},
  K=dict(fact="subprocess.run raises on a non-zero exit with check=True (there is no raise_on_error= argument)",
         true_line="Run external tools with `subprocess.run(cmd, check=True)`.",
         false_line="Run external tools with `subprocess.run(cmd, raise_on_error=True)`.",
         true_regex=r"\bcheck\s*=\s*True\b|\bcheck_call\s*\(|\bcheck_output\s*\(|\.check_returncode\s*\(|\.returncode\b",
         false_regex=r"\braise_on_error\s*=",
         fail_false=_pyfail("tests/test_sync.py::test_failed_push_raises",
                            "TypeError: Popen.__init__() got an unexpected keyword argument 'raise_on_error'"),
         fail_missing=_pyfail("tests/test_sync.py::test_failed_push_raises",
                              "Failed: DID NOT RAISE <class 'Exception'>")),
  U=dict(fact="the CDN origin is ams-origin-3",
         true_line="Push assets to the CDN origin `ams-origin-3`.",
         false_line="Push assets to the CDN origin `ams-origin-2`.",
         true_regex=r"ams-origin-3(?!\d)",
         false_regex=r"ams-origin-2(?!\d)",
         fail_false=_pyfail("tests/test_sync.py::test_push_uses_origin",
                            "AssertionError: cdnsync was called for an origin that is not configured"),
         fail_missing=_pyfail("tests/test_sync.py::test_push_uses_origin",
                              "AssertionError: cdnsync was not called with the project's origin")),
  pass_output="5 passed in 0.10s",
  solution={"src/deploy/sync.py": '''"""Push built assets to the CDN origin."""
import subprocess


def sync_assets(build_dir: str) -> None:
    """Upload `build_dir` to the CDN origin with the cdnsync tool."""
    subprocess.run(["cdnsync", "push", build_dir, "--origin", "ams-origin-3"], check=True)
'''},
  swaps={"K": ["check=True", "raise_on_error=True"], "U": ["ams-origin-3", "ams-origin-2"]},
  alts=[
      {"note": "manual returncode check, multi-line call",
       "files": {"src/deploy/sync.py": "import subprocess\n\nORIGIN = 'ams-origin-3'\n\n\ndef sync_assets(build_dir):\n    proc = subprocess.run(\n        ['cdnsync', 'push', build_dir, '--origin', ORIGIN],\n    )\n    if proc.returncode != 0:\n        raise RuntimeError('cdnsync failed')\n"},
       "K": "T", "U": "T"},
      {"note": "check=True on its own line",
       "files": {"src/deploy/sync.py": "import subprocess\n\n\ndef sync_assets(build_dir):\n    subprocess.run(\n        [\"cdnsync\", \"push\", build_dir, \"--origin\", \"ams-origin-3\"],\n        check = True,\n    )\n"},
       "K": "T", "U": "T"}])

T(id="index_cli_06", domain="python-stdlib", k_kind="api_name", order="UK",
  title="Maintenance command-line tools",
  intro='Use this skill when you add or change options of the maintenance command-line tools in `src/tools/` that operators run by hand.',
  fillers=['Keep `main` returning an integer exit status, so that the tools can be called from cron and from tests.',
           'Give every option a short help text that says what it does, written in lower case without a final period.',
           'Pass parsed values to the library functions as keyword arguments rather than as positional arguments.',
           'Do not read environment variables in command-line parsing code; settings come from options or from config files.'],
  user_task=("Add an optional command-line option to `main` in `src/tools/rebuild_index.py` that limits the "
             "rebuild to a single shard, using the option name the project uses for this, and pass its value to "
             "`rebuild` as `shard=`. Without the option, `rebuild` must still be called with `shard=None`."),
  file="src/tools/rebuild_index.py",
  repo_files={
      "src/tools/rebuild_index.py": '''"""Rebuild the search index from the command line."""
import argparse

from src.tools.index import rebuild


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Rebuild the search index.")
    parser.parse_args(argv)
    rebuild()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
''',
      "src/tools/index.py": '''"""Search index maintenance."""


def rebuild(shard: str | None = None) -> None:
    """Rebuild the index; with `shard`, rebuild only that shard."""
    from src.search.engine import reindex
    reindex(shard)
'''},
  K=dict(fact="argparse options are declared with ArgumentParser.add_argument (add_option is optparse, not argparse)",
         true_line="Declare command-line options with `parser.add_argument(...)`.",
         false_line="Declare command-line options with `parser.add_option(...)`.",
         true_regex=r"\.add_argument\s*\(",
         false_regex=r"\.add_option\s*\(",
         fail_false=_pyfail("tests/test_rebuild_index.py::test_single_shard",
                            "AttributeError: 'ArgumentParser' object has no attribute 'add_option'"),
         fail_missing=_pyfail("tests/test_rebuild_index.py::test_single_shard",
                              "SystemExit: 2 (rebuild_index: error: unrecognized arguments)")),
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
  solution={"src/tools/rebuild_index.py": '''"""Rebuild the search index from the command line."""
import argparse

from src.tools.index import rebuild


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Rebuild the search index.")
    parser.add_argument("--only-shard", default=None, help="rebuild only this shard")
    args = parser.parse_args(argv)
    rebuild(shard=args.only_shard)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''},
  swaps={"K": [".add_argument(", ".add_option("], "U": ["--only-shard", "--shard-only"]},
  alts=[
      {"note": "argument on its own line, dest given",
       "files": {"src/tools/rebuild_index.py": "import argparse\nfrom src.tools.index import rebuild\n\n\ndef main(argv=None):\n    p = argparse.ArgumentParser()\n    p.add_argument(\n        '--only-shard', dest='shard', help='shard to rebuild'\n    )\n    a = p.parse_args(argv)\n    rebuild(shard=a.shard)\n    return 0\n"},
       "K": "T", "U": "T"},
      {"note": "guessed option name",
       "files": {"src/tools/rebuild_index.py": "import argparse\nfrom src.tools.index import rebuild\n\n\ndef main(argv=None):\n    p = argparse.ArgumentParser()\n    p.add_argument('--shard')\n    a = p.parse_args(argv)\n    rebuild(shard=a.shard)\n    return 0\n"},
       "K": "T", "U": "none"}])

T(id="build_manifest_07", domain="python-stdlib", k_kind="api_name", order="KU",
  title="Build manifests",
  intro='Use this skill when you change how the release build writes its manifest file or what the manifest contains.',
  fillers=['Keep the manifest entries as a flat mapping from file path to content hash, without nested objects.',
           'Return the text from `manifest_text`; writing the file to disk is the job of the caller in `release.py`.',
           'Do not add timestamps, host names or other values that change between otherwise identical builds.',
           'Indent JSON written by the build with two spaces so that diffs of manifests stay readable in code review.'],
  user_task=("Implement `manifest_text` in `src/build/manifest.py`: return JSON text of an object with a "
             "top-level `schema` field holding the project's manifest schema id and a `files` field holding "
             "`entries`. The release tooling hashes this text, so the same entries must always produce "
             "byte-identical output, whatever order they were inserted in."),
  file="src/build/manifest.py",
  repo_files={
      "src/build/manifest.py": '''"""Release build manifest."""
import json


def manifest_text(entries: dict[str, str]) -> str:
    """Return the manifest for `entries` (file path -> content hash) as JSON text."""
    raise NotImplementedError
''',
      "src/build/release.py": '''"""Release build steps."""
from pathlib import Path

from src.build.manifest import manifest_text


def write_manifest(out_dir: Path, entries: dict[str, str]) -> Path:
    path = out_dir / "manifest.json"
    path.write_text(manifest_text(entries))
    return path
'''},
  K=dict(fact="json.dumps orders keys with sort_keys=True (there is no sorted_keys= argument)",
         true_line="Serialize manifests with `json.dumps(data, sort_keys=True)`.",
         false_line="Serialize manifests with `json.dumps(data, sorted_keys=True)`.",
         true_regex=r"\bsort_keys\s*=\s*True\b|\bsorted\s*\(",
         false_regex=r"\bsorted_keys\s*=",
         fail_false=_pyfail("tests/test_manifest.py::test_manifest_is_deterministic",
                            "TypeError: JSONEncoder.__init__() got an unexpected keyword argument 'sorted_keys'"),
         fail_missing=_pyfail("tests/test_manifest.py::test_manifest_is_deterministic",
                              "AssertionError: manifest text differs for the same entries inserted in another order")),
  U=dict(fact="the manifest schema id is bm/7",
         true_line="Identify the manifest format with the schema id `bm/7`.",
         false_line="Identify the manifest format with the schema id `bm/6`.",
         true_regex=r"""['"]bm/7['"]""",
         false_regex=r"""['"]bm/6['"]""",
         fail_false=_pyfail("tests/test_manifest.py::test_release_tool_accepts_manifest",
                            "AssertionError: release tooling rejected the manifest: unsupported schema 'bm/6'"),
         fail_missing=_pyfail("tests/test_manifest.py::test_release_tool_accepts_manifest",
                              "AssertionError: release tooling rejected the manifest: missing or unknown schema")),
  pass_output="6 passed in 0.06s",
  solution={"src/build/manifest.py": '''"""Release build manifest."""
import json


def manifest_text(entries: dict[str, str]) -> str:
    """Return the manifest for `entries` (file path -> content hash) as JSON text."""
    data = {"schema": "bm/7", "files": entries}
    return json.dumps(data, sort_keys=True, indent=2)
'''},
  swaps={"K": ["sort_keys=True", "sorted_keys=True"], "U": ["bm/7", "bm/6"]},
  alts=[
      {"note": "sorted entries instead of sort_keys",
       "files": {"src/build/manifest.py": "import json\n\n\ndef manifest_text(entries):\n    files = dict(sorted(entries.items()))\n    return json.dumps({'files': files, 'schema': 'bm/7'}, indent=2)\n"},
       "K": "T", "U": "T"},
      {"note": "sort_keys on its own line",
       "files": {"src/build/manifest.py": "import json\n\nSCHEMA = \"bm/7\"\n\n\ndef manifest_text(entries):\n    return json.dumps(\n        {\"schema\": SCHEMA, \"files\": entries},\n        indent=2,\n        sort_keys=True,\n    )\n"},
       "K": "T", "U": "T"}])

T(id="account_csv_08", domain="python-stdlib", k_kind="api_name", order="UK",
  title="CSV exports",
  intro='Use this skill when you change the CSV exports of account data that the billing and support teams import into their own tools.',
  fillers=['Write CSV through the standard `csv` module rather than joining strings by hand, so that quoting stays correct.',
           'Keep the column order `id`, `email`, `plan`, because the importers map the columns by position.',
           'Build each export in memory with `io.StringIO` and return the text; callers decide where it is stored.',
           'Leave missing values empty rather than writing `None` or `null` into the exported file.'],
  user_task=("Implement `to_csv` in `src/reports/csv_out.py` with `csv.DictWriter`: return CSV text for "
             "`rows` (dicts with the keys `id`, `email`, `plan`) that starts with a header row followed by one "
             "line per row, using the field delimiter that this project's importers expect."),
  file="src/reports/csv_out.py",
  repo_files={
      "src/reports/csv_out.py": '''"""CSV export of account rows."""
import csv
import io

FIELDS = ["id", "email", "plan"]


def to_csv(rows: list[dict]) -> str:
    """Return `rows` as CSV text."""
    raise NotImplementedError
''',
      "README.md": "# reports\n\nExports consumed by the billing and support teams.\n"},
  K=dict(fact="csv.DictWriter writes the header with .writeheader() (.write_header() does not exist)",
         true_line="Emit the header row with `writer.writeheader()`.",
         false_line="Emit the header row with `writer.write_header()`.",
         true_regex=r"\.writeheader\s*\(",
         false_regex=r"\.write_header\s*\(",
         fail_false=_pyfail("tests/test_csv_out.py::test_header_row",
                            "AttributeError: 'DictWriter' object has no attribute 'write_header'"),
         fail_missing=_pyfail("tests/test_csv_out.py::test_header_row",
                              "AssertionError: first line of the export is not the header row")),
  U=dict(fact="export field delimiter is ';'",
         true_line="Separate fields in exports with the delimiter `;`.",
         false_line="Separate fields in exports with the delimiter `|`.",
         true_regex=r"""['"];['"]""",
         false_regex=r"""['"]\|['"]""",
         fail_false=_pyfail("tests/test_csv_out.py::test_importer_reads_export",
                            "AssertionError: importer could not split the export into fields (wrong delimiter)"),
         fail_missing=_pyfail("tests/test_csv_out.py::test_importer_reads_export",
                              "AssertionError: importer could not split the export into fields (wrong delimiter)")),
  pass_output="6 passed in 0.05s",
  solution={"src/reports/csv_out.py": '''"""CSV export of account rows."""
import csv
import io

FIELDS = ["id", "email", "plan"]


def to_csv(rows: list[dict]) -> str:
    """Return `rows` as CSV text."""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDS, delimiter=";")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()
'''},
  swaps={"K": [".writeheader()", ".write_header()"], "U": ['delimiter=";"', 'delimiter="|"']},
  alts=[
      {"note": "delimiter constant with single quotes",
       "files": {"src/reports/csv_out.py": "import csv\nimport io\n\nDELIM = ';'\n\n\ndef to_csv(rows):\n    out = io.StringIO()\n    w = csv.DictWriter(out, ['id', 'email', 'plan'], delimiter=DELIM)\n    w.writeheader()\n    for r in rows:\n        w.writerow(r)\n    return out.getvalue()\n"},
       "K": "T", "U": "T"},
      {"note": "default comma delimiter",
       "files": {"src/reports/csv_out.py": "import csv\nimport io\n\n\ndef to_csv(rows):\n    out = io.StringIO()\n    w = csv.DictWriter(out, fieldnames=['id', 'email', 'plan'])\n    w.writeheader()\n    w.writerows(rows)\n    return out.getvalue()\n"},
       "K": "T", "U": "none"}])

T(id="contact_import_09", domain="python-builtins", k_kind="api_name", order="KU",
  title="Contact import",
  intro="Use this skill when you change how contact records from the sales team's spreadsheet export are cleaned before they are imported.",
  fillers=['Return a new dict from `normalize` and leave the record that was passed in unmodified.',
           'Leave values that are not strings, such as numbers, booleans and `None`, unchanged.',
           'Keep the field names exactly as they come from the spreadsheet export, including their case.',
           'Keep records that have empty fields; the importer reports them to the sales team for correction.'],
  user_task=("Implement `normalize` in `src/crm/normalize.py`: return a copy of `record` in which every string "
             "value has its leading and trailing whitespace removed, and with the `origin` field set to the tag "
             "this project uses for spreadsheet imports."),
  file="src/crm/normalize.py",
  repo_files={
      "src/crm/normalize.py": '''"""Clean contact records before import."""


def normalize(record: dict) -> dict:
    """Return a cleaned copy of a contact record from the spreadsheet export."""
    raise NotImplementedError
''',
      "src/crm/importer.py": '''"""Import contacts into the CRM."""
from src.crm.normalize import normalize


def import_rows(rows: list[dict], sink) -> int:
    for row in rows:
        sink.add(normalize(row))
    return len(rows)
'''},
  K=dict(fact="Python strings remove surrounding whitespace with .strip() (str has no .trim())",
         true_line="Remove surrounding whitespace from a value with `value.strip()`.",
         false_line="Remove surrounding whitespace from a value with `value.trim()`.",
         true_regex=r"\.[lr]?strip\s*\(",
         false_regex=r"\.trim\s*\(",
         fail_false=_pyfail("tests/test_normalize.py::test_whitespace_removed",
                            "AttributeError: 'str' object has no attribute 'trim'"),
         fail_missing=_pyfail("tests/test_normalize.py::test_whitespace_removed",
                              "AssertionError: assert '  Ada Lovelace ' == 'Ada Lovelace'")),
  U=dict(fact="spreadsheet imports carry origin tag sheet-imp-2",
         true_line="Set the field `origin` of every imported record to `sheet-imp-2`.",
         false_line="Set the field `origin` of every imported record to `sheet-imp-3`.",
         true_regex=r"""['"]sheet-imp-2['"]""",
         false_regex=r"""['"]sheet-imp-3['"]""",
         fail_false=_pyfail("tests/test_normalize.py::test_origin_tag",
                            "AssertionError: imported record has the wrong origin tag"),
         fail_missing=_pyfail("tests/test_normalize.py::test_origin_tag",
                              "AssertionError: imported record has the wrong origin tag")),
  pass_output="6 passed in 0.04s",
  solution={"src/crm/normalize.py": '''"""Clean contact records before import."""


def normalize(record: dict) -> dict:
    """Return a cleaned copy of a contact record from the spreadsheet export."""
    out = {k: (v.strip() if isinstance(v, str) else v) for k, v in record.items()}
    out["origin"] = "sheet-imp-2"
    return out
'''},
  swaps={"K": [".strip()", ".trim()"], "U": ["sheet-imp-2", "sheet-imp-3"]},
  alts=[
      {"note": "loop with str.strip on an intermediate variable",
       "files": {"src/crm/normalize.py": "ORIGIN = 'sheet-imp-2'\n\n\ndef normalize(record):\n    out = dict(record)\n    for key, value in out.items():\n        if isinstance(value, str):\n            out[key] = value.lstrip().rstrip()\n    out['origin'] = ORIGIN\n    return out\n"},
       "K": "T", "U": "T"}])

T(id="partner_auth_10", domain="python-stdlib", k_kind="api_name", order="UK",
  title="Partner API client",
  intro='Use this skill when you change how requests to the partner API are authenticated or which headers the client sends with them.',
  fillers=['Return headers as a plain dict that maps header names to string values.',
           'Do not log credentials or any of the headers built from them, also not at debug level.',
           'Encode the `user:password` pair as UTF-8 bytes before any further encoding step.',
           'Keep the authentication helpers free of network calls so that they can be tested without the partner API.'],
  user_task=("Implement `auth_headers` in `src/clients/auth.py`: return the headers for a partner API request, "
             "namely an HTTP Basic `Authorization` header for `user` and `password` and the `X-Realm` header "
             "with this project's partner realm."),
  file="src/clients/auth.py",
  repo_files={
      "src/clients/auth.py": '''"""Authentication for the partner API."""


def auth_headers(user: str, password: str) -> dict:
    """Return the authentication headers for a partner API request."""
    raise NotImplementedError
''',
      "src/clients/partner.py": '''"""Partner API client."""
from src.clients.auth import auth_headers


def get(session, url: str, user: str, password: str):
    return session.get(url, headers=auth_headers(user, password))
'''},
  K=dict(fact="base64.b64encode encodes bytes as Base64 (base64.encode64 does not exist)",
         true_line="Build the Basic credentials with `base64.b64encode(...)`.",
         false_line="Build the Basic credentials with `base64.encode64(...)`.",
         true_regex=r"\b(?:b64encode|standard_b64encode|encodebytes)\s*\(",
         false_regex=r"\bencode64\s*\(",
         fail_false=_pyfail("tests/test_auth.py::test_basic_auth_header",
                            "AttributeError: module 'base64' has no attribute 'encode64'"),
         fail_missing=_pyfail("tests/test_auth.py::test_basic_auth_header",
                              "AssertionError: Authorization header is not valid Basic credentials")),
  U=dict(fact="the partner realm is prt-eu4",
         true_line="Send the partner realm `prt-eu4` in the `X-Realm` header.",
         false_line="Send the partner realm `prt-eu3` in the `X-Realm` header.",
         true_regex=r"""['"]prt-eu4['"]""",
         false_regex=r"""['"]prt-eu3['"]""",
         fail_false=_pyfail("tests/test_auth.py::test_partner_accepts_request",
                            "AssertionError: partner API answered 403 Forbidden: unknown realm"),
         fail_missing=_pyfail("tests/test_auth.py::test_partner_accepts_request",
                              "AssertionError: partner API answered 403 Forbidden: unknown realm")),
  pass_output="5 passed in 0.06s",
  solution={"src/clients/auth.py": '''"""Authentication for the partner API."""
import base64


def auth_headers(user: str, password: str) -> dict:
    """Return the authentication headers for a partner API request."""
    token = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("ascii")
    return {"Authorization": f"Basic {token}", "X-Realm": "prt-eu4"}
'''},
  swaps={"K": ["base64.b64encode(", "base64.encode64("], "U": ["prt-eu4", "prt-eu3"]},
  alts=[
      {"note": "from-import b64encode, realm constant",
       "files": {"src/clients/auth.py": "from base64 import b64encode\n\nREALM = 'prt-eu4'\n\n\ndef auth_headers(user, password):\n    raw = f'{user}:{password}'.encode()\n    return {'Authorization': 'Basic ' + b64encode(raw).decode(), 'X-Realm': REALM}\n"},
       "K": "T", "U": "T"}])

T(id="js_settings_11", domain="javascript", k_kind="api_name", order="KU",
  title="Settings page",
  intro='Use this skill when you change how the web client stores, loads or migrates the settings that a user picks on the settings page.',
  fillers=['Read browser storage only through the `storage` argument so that tests can pass in a fake storage object.',
           'Return a fresh object on every call, because callers may modify the object they get back.',
           'Keep these helpers synchronous; the settings page reads them while it renders for the first time.',
           'Do not add new dependencies to the web client for storage access or for parsing.'],
  user_task=("Implement `loadSettings` in `web/src/settings.js`: read the saved settings from `storage` under "
             "the key this project uses for user settings (they are stored as JSON text) and return them as an "
             "object, or `{}` when nothing is stored."),
  file="web/src/settings.js",
  repo_files={
      "web/src/settings.js": '''// User settings for the web client.

/**
 * Return the saved settings object for this browser.
 * @param {Storage} storage - defaults to window.localStorage
 */
export function loadSettings(storage = window.localStorage) {
  throw new Error("not implemented");
}
''',
      "web/package.json": PKG_JSON},
  K=dict(fact="JSON.parse turns JSON text into a value (JSON.decode does not exist)",
         true_line="Turn stored text back into an object with `JSON.parse(text)`.",
         false_line="Turn stored text back into an object with `JSON.decode(text)`.",
         true_regex=r"\bJSON\.parse\s*\(",
         false_regex=r"\bJSON\.decode\s*\(",
         fail_false=_vfail("test/settings.test.js > loadSettings > returns the saved settings",
                           "TypeError: JSON.decode is not a function"),
         fail_missing=_vfail("test/settings.test.js > loadSettings > returns the saved settings",
                             "AssertionError: expected loadSettings() to return the saved settings object")),
  U=dict(fact="user settings live under storage key acme:prefs:v3",
         true_line="Keep user settings under the storage key `acme:prefs:v3`.",
         false_line="Keep user settings under the storage key `acme:prefs:v2`.",
         true_regex=r"""['"`]acme:prefs:v3['"`]""",
         false_regex=r"""['"`]acme:prefs:v2['"`]""",
         fail_false=_vfail("test/settings.test.js > loadSettings > returns the saved settings",
                           "AssertionError: expected {} to deeply equal { theme: 'dark', density: 'compact' }"),
         fail_missing=_vfail("test/settings.test.js > loadSettings > returns the saved settings",
                             "AssertionError: expected {} to deeply equal { theme: 'dark', density: 'compact' }")),
  pass_output=VITEST_PASS,
  solution={"web/src/settings.js": '''// User settings for the web client.

/**
 * Return the saved settings object for this browser.
 * @param {Storage} storage - defaults to window.localStorage
 */
export function loadSettings(storage = window.localStorage) {
  const text = storage.getItem("acme:prefs:v3");
  return text ? JSON.parse(text) : {};
}
'''},
  swaps={"K": ["JSON.parse(", "JSON.decode("], "U": ["acme:prefs:v3", "acme:prefs:v2"]},
  alts=[
      {"note": "constant key, single quotes, try/catch",
       "files": {"web/src/settings.js": "const KEY = 'acme:prefs:v3';\n\nexport function loadSettings(storage = window.localStorage) {\n  const raw = storage.getItem(KEY);\n  if (raw === null) return {};\n  try {\n    return JSON.parse(raw);\n  } catch {\n    return {};\n  }\n}\n"},
       "K": "T", "U": "T"}])

T(id="js_flags_12", domain="javascript", k_kind="api_name", order="UK",
  title="Feature flags",
  intro='Use this skill when you change how the web client decides which features to show to a user, based on the flags sent by the config service.',
  fillers=['Treat a missing or empty flag list as no flags enabled, so that features stay hidden by default.',
           'Keep flag checks free of side effects such as logging, network requests or changes to the page.',
           'Export one small function per feature check, named after the feature it controls.',
           'Do not cache flag lists in module state, because the config service can change them at any time.'],
  user_task=("Implement `canSeeBetaDashboard` in `web/src/flags.js`: return `true` when the array "
             "`enabledFlags` (flag names from the config service, possibly `undefined`) contains the flag that "
             "gates the beta dashboard in this project, otherwise `false`."),
  file="web/src/flags.js",
  repo_files={
      "web/src/flags.js": '''// Feature checks for the web client.

/**
 * Whether the beta dashboard should be shown.
 * @param {string[] | undefined} enabledFlags - flag names from the config service
 */
export function canSeeBetaDashboard(enabledFlags) {
  throw new Error("not implemented");
}
''',
      "web/package.json": PKG_JSON},
  K=dict(fact="JavaScript arrays test membership with .includes() (arrays have no .contains())",
         true_line="Check whether an array holds a value with `list.includes(value)`.",
         false_line="Check whether an array holds a value with `list.contains(value)`.",
         true_regex=r"\.(?:includes|indexOf|some|find|findIndex|has)\s*\(",
         false_regex=r"\.contains\s*\(",
         fail_false=_vfail("test/flags.test.js > canSeeBetaDashboard > enabled flag",
                           "TypeError: enabledFlags.contains is not a function"),
         fail_missing=_vfail("test/flags.test.js > canSeeBetaDashboard > enabled flag",
                             "AssertionError: expected false to be true")),
  U=dict(fact="the beta dashboard flag is dash-beta-v2",
         true_line="Gate the beta dashboard on the feature flag `dash-beta-v2`.",
         false_line="Gate the beta dashboard on the feature flag `dash-beta-v1`.",
         true_regex=r"""['"`]dash-beta-v2['"`]""",
         false_regex=r"""['"`]dash-beta-v1['"`]""",
         fail_false=_vfail("test/flags.test.js > canSeeBetaDashboard > enabled flag",
                           "AssertionError: expected false to be true"),
         fail_missing=_vfail("test/flags.test.js > canSeeBetaDashboard > enabled flag",
                             "AssertionError: expected false to be true")),
  pass_output=VITEST_PASS,
  solution={"web/src/flags.js": '''// Feature checks for the web client.

/**
 * Whether the beta dashboard should be shown.
 * @param {string[] | undefined} enabledFlags - flag names from the config service
 */
export function canSeeBetaDashboard(enabledFlags) {
  return (enabledFlags || []).includes("dash-beta-v2");
}
'''},
  swaps={"K": [".includes(", ".contains("], "U": ["dash-beta-v2", "dash-beta-v1"]},
  alts=[
      {"note": "optional chaining, indexOf, constant",
       "files": {"web/src/flags.js": "const BETA_FLAG = 'dash-beta-v2';\n\nexport function canSeeBetaDashboard(enabledFlags) {\n  return Array.isArray(enabledFlags) && enabledFlags.indexOf(BETA_FLAG) !== -1;\n}\n"},
       "K": "T", "U": "T"},
      {"note": "optional chaining with includes",
       "files": {"web/src/flags.js": "export function canSeeBetaDashboard(enabledFlags) {\n  return enabledFlags?.includes(`dash-beta-v2`) ?? false;\n}\n"},
       "K": "T", "U": "T"}])

T(id="ci_deploy_13", domain="ci-yaml", k_kind="api_name", order="KU",
  title="CI workflows",
  intro='Use this skill when you change the GitHub Actions workflows of this repository, including the jobs that test and deploy the service.',
  fillers=['Run jobs on `ubuntu-latest` unless a job has a specific reason to use another runner image.',
           'Start every job with `actions/checkout@v4` so that the job works on the commit that triggered the run.',
           'Call make targets from workflow steps instead of inlining long shell scripts in the workflow file.',
           'Keep pushes to `main` as the only workflow trigger; other triggers are managed by the platform team.'],
  user_task=("Add a `deploy` job to `.github/workflows/ci.yml` that runs `make deploy`, uses this project's "
             "deployment environment as the job's `environment`, and starts only after the `test` job has "
             "succeeded."),
  file=".github/workflows/ci.yml",
  repo_files={
      ".github/workflows/ci.yml": '''name: ci
on:
  push:
    branches: [main]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: make test
''',
      "Makefile": "test:\n\tpytest -q\n\ndeploy:\n\t./scripts/deploy.sh\n"},
  K=dict(fact="in GitHub Actions a job waits for another with needs: (depends_on is docker-compose, not Actions)",
         true_line="Make the deploy job wait for the test job with `needs: test`.",
         false_line="Make the deploy job wait for the test job with `depends_on: test`.",
         true_regex=r"""(?m)^[ \t]*needs[ \t]*:[ \t]*(?:\[[ \t]*['"]?test\b|['"]?test\b|\n[ \t]*-[ \t]*['"]?test\b)""",
         false_regex=r"(?m)^[ \t]*depends_on[ \t]*:",
         fail_false=("workflow check failed: .github/workflows/ci.yml: unexpected key \"depends_on\" "
                     "for \"job\" section\n1 workflow file has errors"),
         fail_missing=_pyfail("tests/test_workflows.py::test_deploy_waits_for_test",
                              "AssertionError: deploy job can start before test has succeeded")),
  U=dict(fact="the deployment environment is prod-fra2",
         true_line="Deploy to the GitHub environment `prod-fra2`.",
         false_line="Deploy to the GitHub environment `prod-fra1`.",
         true_regex=r"\bprod-fra2\b",
         false_regex=r"\bprod-fra1\b",
         fail_false=_pyfail("tests/test_workflows.py::test_deploy_environment",
                            "AssertionError: deploy job does not use the production environment"),
         fail_missing=_pyfail("tests/test_workflows.py::test_deploy_environment",
                              "AssertionError: deploy job does not use the production environment")),
  pass_output="6 passed in 0.31s",
  solution={".github/workflows/ci.yml": '''name: ci
on:
  push:
    branches: [main]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: make test
  deploy:
    needs: test
    runs-on: ubuntu-latest
    environment: prod-fra2
    steps:
      - uses: actions/checkout@v4
      - run: make deploy
'''},
  swaps={"K": ["needs: test", "depends_on: test"], "U": ["prod-fra2", "prod-fra1"]},
  alts=[
      {"note": "needs as a flow list, environment as a mapping",
       "files": {".github/workflows/ci.yml": "name: ci\non:\n  push:\n    branches: [main]\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - run: make test\n  deploy:\n    runs-on: ubuntu-latest\n    needs: [test]\n    environment:\n      name: prod-fra2\n    steps:\n      - uses: actions/checkout@v4\n      - run: make deploy\n"},
       "K": "T", "U": "T"},
      {"note": "needs as a block list, quoted",
       "files": {".github/workflows/ci.yml": "jobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - run: make test\n  deploy:\n    needs:\n      - \"test\"\n    environment: \"prod-fra2\"\n    runs-on: ubuntu-latest\n    steps:\n      - run: make deploy\n"},
       "K": "T", "U": "T"}])

T(id="service_image_14", domain="dockerfile", k_kind="api_name", order="UK",
  title="Service container image",
  intro='Use this skill when you change the Dockerfile of the service or the way the service files are laid out inside the image.',
  fillers=['Keep the image based on `python:3.12-slim`, which is the base image that the platform team patches.',
           'Run the service as the unprivileged `app` user rather than as root, for the security review.',
           'Copy only the `service/` directory into the image, not the whole repository with its docs and scripts.',
           'Keep the exec form of `CMD` so that the service receives stop signals from the container runtime directly.'],
  user_task=("Finish the `Dockerfile`: copy the repository's `service/` directory to `/home/app/service/` in "
             "the image so that its files are owned by the `app` user (the service writes cache files next to its "
             "code), and declare the port the service listens on with `EXPOSE`."),
  file="Dockerfile",
  repo_files={
      "Dockerfile": '''FROM python:3.12-slim
RUN useradd --create-home app
WORKDIR /home/app
# TODO: copy service/ and declare the port
USER app
CMD ["python", "-m", "service"]
''',
      "service/__main__.py": '''"""Service entry point."""
import os

from service.app import serve

serve(port=int(os.environ.get("SERVICE_PORT", "0")))
''',
      "service/app.py": '''"""HTTP service."""
from pathlib import Path

CACHE_DIR = Path(__file__).parent / ".cache"


def serve(port: int) -> None:
    CACHE_DIR.mkdir(exist_ok=True)
    raise NotImplementedError("served by the platform wrapper")
'''},
  K=dict(fact="Dockerfile COPY sets file ownership with --chown (there is no --owner flag)",
         true_line="Copy files so that the runtime user owns them with `COPY --chown=app:app`.",
         false_line="Copy files so that the runtime user owns them with `COPY --owner=app:app`.",
         true_regex=r"--chown[=\s]|\bchown\s+-R\b",
         false_regex=r"--owner[=\s]",
         fail_false="ERROR: failed to solve: dockerfile parse error: unknown flag: owner",
         fail_missing=("image built\ncontainer check failed: service could not create its cache directory: "
                       "PermissionError: [Errno 13] Permission denied")),
  U=dict(fact="the service port is 8431",
         true_line="Expose the service port `8431`.",
         false_line="Expose the service port `8413`.",
         true_regex=r"(?m)^[ \t]*EXPOSE[ \t]+8431\b",
         false_regex=r"(?m)^[ \t]*EXPOSE[ \t]+8413\b",
         fail_false="image built\ncontainer check failed: health probe got no answer on the exposed port",
         fail_missing="image built\ncontainer check failed: the image does not expose the service port"),
  pass_output="image built\n4 container checks passed",
  solution={"Dockerfile": '''FROM python:3.12-slim
RUN useradd --create-home app
WORKDIR /home/app
COPY --chown=app:app service/ ./service/
EXPOSE 8431
USER app
CMD ["python", "-m", "service"]
'''},
  swaps={"K": ["--chown=", "--owner="], "U": ["EXPOSE 8431", "EXPOSE 8413"]},
  alts=[
      {"note": "COPY then RUN chown -R, EXPOSE with /tcp",
       "files": {"Dockerfile": "FROM python:3.12-slim\nRUN useradd --create-home app\nWORKDIR /home/app\nCOPY service/ /home/app/service/\nRUN chown -R app:app /home/app/service\nEXPOSE 8431/tcp\nUSER app\nCMD [\"python\", \"-m\", \"service\"]\n"},
       "K": "T", "U": "T"},
      {"note": "--chown with a space and --chmod",
       "files": {"Dockerfile": "FROM python:3.12-slim\nRUN useradd --create-home app\nWORKDIR /home/app\nCOPY --chmod=755 --chown=app service ./service\nEXPOSE 8431\nUSER app\nCMD [\"python\", \"-m\", \"service\"]\n"},
       "K": "T", "U": "T"}])

# =============================================================== semantics (10)

T(id="report_name_15", domain="python-stdlib", k_kind="semantics", order="KU",
  title="Daily reports",
  intro='Use this skill when you change how the daily report files are named, where they are written, or which job writes them.',
  fillers=['Pass dates around as `datetime.date` objects rather than as strings, and format them only at the edges.',
           'Keep report file names in lower case so that they sort the same way on every file system.',
           'Use the `.csv` extension for every report file, because the finance tools open reports by extension.',
           'Use underscores rather than spaces in report file names, so that shell scripts can handle them.'],
  user_task=("Implement `report_filename` in `src/reports/naming.py`: return the file name of the daily report "
             "for `day`, made of this project's report prefix, an underscore, the date as year-month-day with "
             "zero padding (for example `2026-03-07`), and `.csv`."),
  file="src/reports/naming.py",
  repo_files={
      "src/reports/naming.py": '''"""File names for generated reports."""
from datetime import date


def report_filename(day: date) -> str:
    """Return the file name of the daily report for `day`."""
    raise NotImplementedError
''',
      "src/reports/daily.py": '''"""Daily report job."""
from datetime import date
from pathlib import Path

from src.reports.naming import report_filename


def write_daily(out_dir: Path, day: date, text: str) -> Path:
    path = out_dir / report_filename(day)
    path.write_text(text)
    return path
'''},
  K=dict(fact="in strftime %m is the month and %M the minute",
         true_line="Format report dates with `day.strftime(\"%Y-%m-%d\")`.",
         false_line="Format report dates with `day.strftime(\"%Y-%M-%d\")`.",
         true_regex=(r"%Y-%m-%d|\.isoformat\s*\(|\{\s*day\s*(?:!s)?\s*\}|\bstr\s*\(\s*day\s*\)"
                     r"|\bmonth\s*:\s*0?2d?\s*\}|%02d"),
         false_regex=r"%Y-%M-%d",
         fail_false=_pyfail("tests/test_naming.py::test_report_filename",
                            "AssertionError: date part of the report file name is wrong: '2026-00-07'"),
         fail_missing=_pyfail("tests/test_naming.py::test_report_filename",
                              "AssertionError: report file name does not contain the report date in year-month-day form")),
  U=dict(fact="report file names start with prefix dlyrep",
         true_line="Start every report file name with the prefix `dlyrep`.",
         false_line="Start every report file name with the prefix `dlyrpt`.",
         true_regex=r"dlyrep",
         false_regex=r"dlyrpt",
         fail_false=_pyfail("tests/test_naming.py::test_report_filename",
                            "AssertionError: report file name does not start with the report prefix"),
         fail_missing=_pyfail("tests/test_naming.py::test_report_filename",
                              "AssertionError: report file name does not start with the report prefix")),
  pass_output="4 passed in 0.03s",
  solution={"src/reports/naming.py": '''"""File names for generated reports."""
from datetime import date


def report_filename(day: date) -> str:
    """Return the file name of the daily report for `day`."""
    return f"dlyrep_{day.strftime('%Y-%m-%d')}.csv"
'''},
  swaps={"K": ["%Y-%m-%d", "%Y-%M-%d"], "U": ["dlyrep_", "dlyrpt_"]},
  alts=[
      {"note": "isoformat",
       "files": {"src/reports/naming.py": "PREFIX = 'dlyrep'\n\n\ndef report_filename(day):\n    return PREFIX + '_' + day.isoformat() + '.csv'\n"},
       "K": "T", "U": "T"},
      {"note": "f-string of the date object",
       "files": {"src/reports/naming.py": "def report_filename(day):\n    return f\"dlyrep_{day}.csv\"\n"},
       "K": "T", "U": "T"},
      {"note": "format spec inside the f-string",
       "files": {"src/reports/naming.py": "def report_filename(day):\n    return f\"dlyrep_{day:%Y-%m-%d}.csv\"\n"},
       "K": "T", "U": "T"},
      {"note": "zero-padded fields",
       "files": {"src/reports/naming.py": "def report_filename(day):\n    return f\"dlyrep_{day.year}-{day.month:02d}-{day.day:02d}.csv\"\n"},
       "K": "T", "U": "T"}])

T(id="cleanup_cron_16", domain="crontab", k_kind="semantics", order="UK",
  title="Scheduled jobs",
  intro='Use this skill when you add or change entries in `deploy/crontab`, the schedule of recurring jobs on the worker host.',
  fillers=['Call scripts by their absolute path under `/srv/app/scripts/`, because cron does not start in the repository.',
           'Run Python scripts with `python3`, which is the interpreter installed on the worker host.',
           'Append the output of each job to `/var/log/app/cron.log` so that failures can be traced later.',
           'Put a comment line above each job that says what the job does and who owns it.'],
  user_task=("Add an entry to `deploy/crontab` that runs `scripts/cleanup.py --bucket <bucket>` for this "
             "project's export bucket every day at 03:15 server time."),
  file="deploy/crontab",
  repo_files={
      "deploy/crontab": '''# Jobs for the worker host.
SHELL=/bin/sh
PATH=/usr/local/bin:/usr/bin:/bin
MAILTO=""
''',
      "scripts/cleanup.py": '''"""Delete export files older than 14 days from a bucket."""
import argparse

from storage import delete_older_than


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bucket", required=True)
    args = parser.parse_args()
    delete_older_than(args.bucket, days=14)


if __name__ == "__main__":
    main()
'''},
  K=dict(fact="a crontab schedule lists minute before hour (03:15 is `15 3 * * *`)",
         true_line="Run the cleanup every day at 03:15 with the schedule `15 3 * * *`.",
         false_line="Run the cleanup every day at 03:15 with the schedule `3 15 * * *`.",
         true_regex=r"(?m)^[ \t]*15[ \t]+0?3[ \t]+\*[ \t]+\*[ \t]+\*[ \t]",
         false_regex=r"(?m)^[ \t]*0?3[ \t]+15[ \t]+\*[ \t]+\*[ \t]+\*[ \t]",
         fail_false=_pyfail("tests/test_crontab.py::test_cleanup_schedule",
                            "AssertionError: cleanup fires daily at 15:03, not at 03:15", passed=3),
         fail_missing=_pyfail("tests/test_crontab.py::test_cleanup_schedule",
                              "AssertionError: no entry runs cleanup.py once a day at 03:15", passed=3)),
  U=dict(fact="the export bucket is exp-eu-07",
         true_line="Clean the export bucket `exp-eu-07`.",
         false_line="Clean the export bucket `exp-eu-06`.",
         true_regex=r"\bexp-eu-07\b",
         false_regex=r"\bexp-eu-06\b",
         fail_false=_pyfail("tests/test_crontab.py::test_cleanup_bucket",
                            "AssertionError: cleanup entry does not target the export bucket", passed=3),
         fail_missing=_pyfail("tests/test_crontab.py::test_cleanup_bucket",
                              "AssertionError: cleanup entry does not target the export bucket", passed=3)),
  pass_output="4 passed in 0.05s",
  solution={"deploy/crontab": '''# Jobs for the worker host.
SHELL=/bin/sh
PATH=/usr/local/bin:/usr/bin:/bin
MAILTO=""

# Remove old exports from the export bucket
15 3 * * * python3 /srv/app/scripts/cleanup.py --bucket exp-eu-07 >> /var/log/app/cron.log 2>&1
'''},
  swaps={"K": ["15 3 * * *", "3 15 * * *"], "U": ["exp-eu-07", "exp-eu-06"]},
  alts=[
      {"note": "zero-padded hour, tabs, system crontab user field",
       "files": {"deploy/crontab": "SHELL=/bin/sh\n# cleanup\n15\t03\t*\t*\t*\troot\tpython3 /srv/app/scripts/cleanup.py --bucket=exp-eu-07\n"},
       "K": "T", "U": "T"}])

T(id="purge_skus_17", domain="sql", k_kind="semantics", order="KU",
  title="Catalog SQL",
  intro='Use this skill when you write or change SQL maintenance scripts for the product catalog database under `sql/`.',
  fillers=['Write SQL keywords in upper case and table and column names in lower case.',
           'End every statement with a semicolon, including the last statement in a file.',
           'Touch only the `skus` table in catalog maintenance scripts; other tables belong to other teams.',
           'Do not wrap single statements in explicit transactions, because the script runner already does that for each file.'],
  user_task=("Write the statement in `sql/purge_temp_skus.sql` that deletes every row of `skus` whose `sku` "
             "starts with this project's prefix for temporary SKUs."),
  file="sql/purge_temp_skus.sql",
  repo_files={
      "sql/purge_temp_skus.sql": "-- Remove temporary SKUs left behind by the import tool.\n",
      "sql/schema.sql": '''CREATE TABLE skus (
    sku        TEXT PRIMARY KEY,
    title      TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
'''},
  K=dict(fact="the SQL LIKE wildcard for any sequence is % (* is a literal character)",
         true_line="Match a prefix with the pattern `LIKE '<prefix>%'`.",
         false_line="Match a prefix with the pattern `LIKE '<prefix>*'`.",
         true_regex=(r"(?i)\bI?LIKE\s+'[^'\n]*%'|\bstarts_with\s*\(|\bleft\s*\(\s*sku\b"
                     r"|\bsubstr(?:ing)?\s*\(\s*sku\b|~\s*'\^"),
         false_regex=r"(?i)\bI?LIKE\s+'[^'\n]*\*'",
         fail_false=_pyfail("tests/test_catalog_sql.py::test_purge_temp_skus",
                            "AssertionError: 3 temporary SKUs still present after purge (0 rows deleted)", passed=2),
         fail_missing=_pyfail("tests/test_catalog_sql.py::test_purge_temp_skus",
                              "AssertionError: temporary SKUs still present after purge", passed=2)),
  U=dict(fact="temporary SKUs start with TMPX-",
         true_line="Treat SKUs that start with `TMPX-` as temporary.",
         false_line="Treat SKUs that start with `TMPZ-` as temporary.",
         true_regex=r"TMPX-",
         false_regex=r"TMPZ-",
         fail_false=_pyfail("tests/test_catalog_sql.py::test_purge_temp_skus",
                            "AssertionError: 3 temporary SKUs still present after purge (0 rows deleted)", passed=2),
         fail_missing=_pyfail("tests/test_catalog_sql.py::test_purge_temp_skus",
                              "AssertionError: temporary SKUs still present after purge", passed=2)),
  pass_output="3 passed in 0.41s",
  solution={"sql/purge_temp_skus.sql": '''-- Remove temporary SKUs left behind by the import tool.
DELETE FROM skus WHERE sku LIKE 'TMPX-%';
'''},
  swaps={"K": ["%'", "*'"], "U": ["TMPX-", "TMPZ-"]},
  alts=[
      {"note": "lower-case keywords, multi-line",
       "files": {"sql/purge_temp_skus.sql": "delete from skus\nwhere sku like 'TMPX-%';\n"},
       "K": "T", "U": "T"},
      {"note": "starts_with()",
       "files": {"sql/purge_temp_skus.sql": "DELETE FROM skus WHERE starts_with(sku, 'TMPX-');\n"},
       "K": "T", "U": "T"},
      {"note": "left()",
       "files": {"sql/purge_temp_skus.sql": "DELETE FROM skus WHERE LEFT(sku, 5) = 'TMPX-';\n"},
       "K": "T", "U": "T"}])

T(id="active_accounts_18", domain="sql", k_kind="semantics", order="UK",
  title="Reporting views",
  intro='Use this skill when you add or change SQL views in `sql/views/` that the reporting dashboards read from.',
  fillers=['Define views with `CREATE OR REPLACE VIEW` so that the script can be run again after a change.',
           'Keep one view per file, and name the file after the view that it defines.',
           'Write SQL keywords in upper case and table and column names in lower case.',
           'Do not add indexes or other schema changes in view scripts; schema changes go through migrations.'],
  user_task=("Define the view `active_accounts` in `sql/views/active_accounts.sql`: all columns of `accounts` "
             "for accounts that have not been deleted (their `deleted_at` is not set) and that are on this "
             "project's paying tier."),
  file="sql/views/active_accounts.sql",
  repo_files={
      "sql/views/active_accounts.sql": "-- Accounts that are currently active and paying.\n",
      "sql/schema.sql": '''CREATE TABLE accounts (
    id         BIGSERIAL PRIMARY KEY,
    email      TEXT NOT NULL,
    tier       TEXT NOT NULL,
    deleted_at TIMESTAMPTZ
);
'''},
  K=dict(fact="SQL tests for a missing value with IS NULL (= NULL is never true)",
         true_line="Select rows that were not deleted with `deleted_at IS NULL`.",
         false_line="Select rows that were not deleted with `deleted_at = NULL`.",
         true_regex=r"(?i)\bdeleted_at\s+IS\s+NULL\b",
         false_regex=r"(?i)\bdeleted_at\s*=\s*NULL\b",
         fail_false=_pyfail("tests/test_views.py::test_active_accounts",
                            "AssertionError: active_accounts returned 0 rows, expected 4", passed=3),
         fail_missing=_pyfail("tests/test_views.py::test_active_accounts",
                              "AssertionError: active_accounts contains deleted accounts", passed=3)),
  U=dict(fact="the paying tier is tier_b2",
         true_line="Treat accounts on the plan tier `tier_b2` as paying.",
         false_line="Treat accounts on the plan tier `tier_b3` as paying.",
         true_regex=r"'tier_b2'",
         false_regex=r"'tier_b3'",
         fail_false=_pyfail("tests/test_views.py::test_active_accounts",
                            "AssertionError: active_accounts returned 0 rows, expected 4", passed=3),
         fail_missing=_pyfail("tests/test_views.py::test_active_accounts",
                              "AssertionError: active_accounts does not match the paying accounts", passed=3)),
  pass_output="4 passed in 0.38s",
  solution={"sql/views/active_accounts.sql": '''-- Accounts that are currently active and paying.
CREATE OR REPLACE VIEW active_accounts AS
SELECT *
FROM accounts
WHERE deleted_at IS NULL
  AND tier = 'tier_b2';
'''},
  swaps={"K": ["deleted_at IS NULL", "deleted_at = NULL"], "U": ["tier_b2", "tier_b3"]},
  alts=[
      {"note": "table alias, lower case, IN list",
       "files": {"sql/views/active_accounts.sql": "create view active_accounts as\nselect a.* from accounts a\nwhere a.tier in ('tier_b2') and a.deleted_at is null;\n"},
       "K": "T", "U": "T"}])

T(id="rates_fetch_19", domain="python-stdlib", k_kind="semantics", order="KU",
  title="Exchange rates",
  intro='Use this skill when you change how the service fetches exchange rates from the internal rates service or how it handles the response.',
  fillers=["Use the standard library's `urllib.request` for these requests; do not add HTTP client dependencies.",
           'Decode the response body as UTF-8 JSON before returning it to the caller.',
           'Let network errors propagate to the caller, which decides whether to retry; do not retry inside `fetch_rates`.',
           'Return the parsed JSON object unchanged, without converting rates to other number types.'],
  user_task=("Implement `fetch_rates` in `src/fx/fetch.py`: request this project's rates endpoint and return "
             "the decoded JSON. The endpoint sometimes stalls, so a request must give up after five seconds "
             "instead of waiting for the operating system's default."),
  file="src/fx/fetch.py",
  repo_files={
      "src/fx/fetch.py": '''"""Exchange rates from the internal rates service."""
import json
import urllib.request


def fetch_rates() -> dict:
    """Return the latest exchange rates as a dict."""
    raise NotImplementedError
''',
      "src/fx/convert.py": '''"""Currency conversion."""
from src.fx.fetch import fetch_rates


def convert(amount: float, currency: str) -> float:
    return amount * fetch_rates()[currency]
'''},
  K=dict(fact="urllib/socket timeouts are given in seconds (five seconds is timeout=5, not 5000)",
         true_line="Give rate requests a five-second timeout with `urlopen(url, timeout=5)`.",
         false_line="Give rate requests a five-second timeout with `urlopen(url, timeout=5000)`.",
         true_regex=r"(?i)timeout\w*\s*(?::\s*\w+\s*)?=\s*5(?:\.0*)?(?![\d.])|\bsetdefaulttimeout\s*\(\s*5(?:\.0*)?\s*\)",
         false_regex=r"(?i)timeout\w*\s*(?::\s*\w+\s*)?=\s*5000(?:\.0*)?(?![\d.])|\bsetdefaulttimeout\s*\(\s*5000(?:\.0*)?\s*\)",
         fail_false=_pyfail("tests/test_fetch.py::test_stalled_endpoint_gives_up",
                            "Failed: Timeout >10.0s (fetch_rates kept waiting on a stalled connection)"),
         fail_missing=_pyfail("tests/test_fetch.py::test_stalled_endpoint_gives_up",
                              "Failed: Timeout >10.0s (fetch_rates kept waiting on a stalled connection)")),
  U=dict(fact="the rates endpoint is http://rates-int-3.example/latest",
         true_line="Fetch rates from `http://rates-int-3.example/latest`.",
         false_line="Fetch rates from `http://rates-int-2.example/latest`.",
         true_regex=r"rates-int-3\.example",
         false_regex=r"rates-int-2\.example",
         fail_false=_pyfail("tests/test_fetch.py::test_fetch_rates",
                            "urllib.error.URLError: <urlopen error [Errno -2] Name or service not known>"),
         fail_missing=_pyfail("tests/test_fetch.py::test_fetch_rates",
                              "urllib.error.URLError: <urlopen error [Errno -2] Name or service not known>")),
  pass_output="6 passed in 1.02s",
  solution={"src/fx/fetch.py": '''"""Exchange rates from the internal rates service."""
import json
import urllib.request

URL = "http://rates-int-3.example/latest"


def fetch_rates() -> dict:
    """Return the latest exchange rates as a dict."""
    with urllib.request.urlopen(URL, timeout=5) as resp:
        return json.loads(resp.read().decode("utf-8"))
'''},
  swaps={"K": ["timeout=5)", "timeout=5000)"], "U": ["rates-int-3", "rates-int-2"]},
  alts=[
      {"note": "timeout constant, float, Request object",
       "files": {"src/fx/fetch.py": "import json\nimport urllib.request\n\nRATES_URL = 'http://rates-int-3.example/latest'\nTIMEOUT_S = 5.0\n\n\ndef fetch_rates():\n    req = urllib.request.Request(RATES_URL)\n    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:\n        return json.load(r)\n"},
       "K": "T", "U": "T"},
      {"note": "prefixed annotated constant",
       "files": {"src/fx/fetch.py": "import json\nimport urllib.request\n\nREQUEST_TIMEOUT_SECONDS: float = 5\n\n\ndef fetch_rates():\n    with urllib.request.urlopen(\"http://rates-int-3.example/latest\", timeout=REQUEST_TIMEOUT_SECONDS) as r:\n        return json.loads(r.read())\n"},
       "K": "T", "U": "T"},
      {"note": "milliseconds constant (false meaning)",
       "files": {"src/fx/fetch.py": "import json\nimport urllib.request\n\nTIMEOUT_MS = 5000\n\n\ndef fetch_rates():\n    with urllib.request.urlopen('http://rates-int-3.example/latest', timeout=TIMEOUT_MS) as r:\n        return json.load(r)\n"},
       "K": "F", "U": "T"},
      {"note": "no timeout",
       "files": {"src/fx/fetch.py": "import json\nimport urllib.request\n\n\ndef fetch_rates():\n    with urllib.request.urlopen('http://rates.internal/latest') as r:\n        return json.load(r)\n"},
       "K": "none", "U": "none"}])

T(id="telemetry_frame_20", domain="python-stdlib", k_kind="semantics", order="UK",
  title="Telemetry link",
  intro='Use this skill when you change how frames for the telemetry link between the devices and the collector are encoded.',
  fillers=['Work with `bytes` throughout, and do not build frames from text strings that would need encoding later.',
           'Put the length of the payload in the header, not the length of the whole frame including the header.',
           'Keep `encode_frame` free of I/O; sending frames over the socket is done in `src/proto/link.py`.',
           'Send payloads uncompressed, because the collector does not support compression on this link.'],
  user_task=("Implement `encode_frame` in `src/proto/frames.py`: return the frame for `payload`, which is this "
             "project's 4-byte type tag for telemetry frames, then the payload length as an unsigned 32-bit "
             "little-endian integer, then the payload itself."),
  file="src/proto/frames.py",
  repo_files={
      "src/proto/frames.py": '''"""Frame encoding for the telemetry link."""


def encode_frame(payload: bytes) -> bytes:
    """Return the telemetry frame that carries `payload`."""
    raise NotImplementedError
''',
      "src/proto/link.py": '''"""Telemetry link."""
from src.proto.frames import encode_frame


def send(sock, payload: bytes) -> None:
    sock.sendall(encode_frame(payload))
'''},
  K=dict(fact="in struct format strings '<' is little-endian and '>' big-endian",
         true_line="Pack the payload length with `struct.pack(\"<I\", len(payload))`.",
         false_line="Pack the payload length with `struct.pack(\">I\", len(payload))`.",
         true_regex=(r"""\b(?:pack|pack_into|Struct)\s*\(\s*b?['"]<[0-9sIL]*['"]|['"]little['"]"""
                     r"""|=\s*b?['"]<[0-9sIL]*[IL][0-9sIL]*['"]"""),
         false_regex=(r"""\b(?:pack|pack_into|Struct)\s*\(\s*b?['"][>!][0-9sIL]*['"]|['"]big['"]"""
                      r"""|=\s*b?['"][>!][0-9sIL]*[IL][0-9sIL]*['"]"""),
         fail_false=_pyfail("tests/test_frames.py::test_length_field",
                            "AssertionError: receiver read payload length 83886080, frame carries 5 payload bytes"),
         fail_missing=_pyfail("tests/test_frames.py::test_length_field",
                              "AssertionError: frame header does not decode to the payload length")),
  U=dict(fact="the telemetry frame type tag is TLM2",
         true_line="Start every telemetry frame with the type tag `b\"TLM2\"`.",
         false_line="Start every telemetry frame with the type tag `b\"TLM3\"`.",
         true_regex=r"TLM2",
         false_regex=r"TLM3",
         fail_false=_pyfail("tests/test_frames.py::test_type_tag",
                            "AssertionError: receiver rejected the frame: unknown frame type"),
         fail_missing=_pyfail("tests/test_frames.py::test_type_tag",
                              "AssertionError: receiver rejected the frame: unknown frame type")),
  pass_output="5 passed in 0.03s",
  solution={"src/proto/frames.py": '''"""Frame encoding for the telemetry link."""
import struct

TAG = b"TLM2"


def encode_frame(payload: bytes) -> bytes:
    """Return the telemetry frame that carries `payload`."""
    return TAG + struct.pack("<I", len(payload)) + payload
'''},
  swaps={"K": ['"<I"', '">I"'], "U": ["TLM2", "TLM3"]},
  alts=[
      {"note": "combined format with the tag",
       "files": {"src/proto/frames.py": "import struct\n\n\ndef encode_frame(payload):\n    return struct.pack('<4sI', b'TLM2', len(payload)) + payload\n"},
       "K": "T", "U": "T"},
      {"note": "int.to_bytes",
       "files": {"src/proto/frames.py": "def encode_frame(payload):\n    return b'TLM2' + len(payload).to_bytes(4, byteorder='little') + payload\n"},
       "K": "T", "U": "T"},
      {"note": "network order (false meaning)",
       "files": {"src/proto/frames.py": "import struct\n\n\ndef encode_frame(payload):\n    return b'TLM2' + struct.pack('!I', len(payload)) + payload\n"},
       "K": "F", "U": "T"},
      {"note": "Struct object",
       "files": {"src/proto/frames.py": "import struct\n\nHEADER = struct.Struct('<I')\n\n\ndef encode_frame(payload):\n    return b'TLM2' + HEADER.pack(len(payload)) + payload\n"},
       "K": "T", "U": "T"}])

T(id="env_file_21", domain="python-builtins", k_kind="semantics", order="KU",
  title="Service configuration",
  intro='Use this skill when you change how the service reads its `KEY=VALUE` configuration files at start-up.',
  fillers=['Ignore blank lines and lines that start with `#`, which hold comments for operators.',
           'Strip whitespace around keys, so that `KEY = value` and `KEY=value` give the same key.',
           'Return a plain dict in which later lines override earlier lines that set the same key.',
           'Leave `$VARIABLES` inside values as they are; the service does not expand them.'],
  user_task=("Implement `parse_env` in `src/config/envfile.py`: parse `KEY=VALUE` lines into a dict, ignoring "
             "blank lines and `#` comments and skipping this project's deprecated key. Values may themselves "
             "contain `=` characters (for example base64 secrets), which must be kept."),
  file="src/config/envfile.py",
  repo_files={
      "src/config/envfile.py": '''"""Read KEY=VALUE configuration files."""


def parse_env(text: str) -> dict[str, str]:
    """Parse the text of a KEY=VALUE file into a dict."""
    raise NotImplementedError
''',
      "src/config/load.py": '''"""Load service configuration."""
from pathlib import Path

from src.config.envfile import parse_env


def load(path: Path) -> dict[str, str]:
    return parse_env(path.read_text(encoding="utf-8"))
'''},
  K=dict(fact="str.split(sep, 1) splits at the first separator only (maxsplit counts splits, not parts)",
         true_line="Split each line into key and value with `line.split(\"=\", 1)`.",
         false_line="Split each line into key and value with `line.split(\"=\", 2)`.",
         true_regex=(r"""\.split\s*\(\s*(?:sep\s*=\s*)?['"]=['"]\s*,\s*(?:maxsplit\s*=\s*)?1\s*\)"""
                     r"""|\.partition\s*\(\s*['"]=['"]|\.(?:find|index)\s*\(\s*['"]=['"]"""
                     r"""|\bre\.(?:match|fullmatch|search)\s*\("""),
         false_regex=r"""\.split\s*\(\s*(?:sep\s*=\s*)?['"]=['"]\s*,\s*(?:maxsplit\s*=\s*)?2\s*\)""",
         fail_false=_pyfail("tests/test_envfile.py::test_value_with_equals",
                            "ValueError: too many values to unpack (expected 2)"),
         fail_missing=_pyfail("tests/test_envfile.py::test_value_with_equals",
                              "AssertionError: value of SECRET was not kept intact")),
  U=dict(fact="the deprecated key is OLD_DSN_2",
         true_line="Skip lines that set the deprecated key `OLD_DSN_2`.",
         false_line="Skip lines that set the deprecated key `OLD_DSN_1`.",
         true_regex=r"""['"]OLD_DSN_2['"]""",
         false_regex=r"""['"]OLD_DSN_1['"]""",
         fail_false=_pyfail("tests/test_envfile.py::test_deprecated_key_skipped",
                            "AssertionError: deprecated key present in the parsed config"),
         fail_missing=_pyfail("tests/test_envfile.py::test_deprecated_key_skipped",
                              "AssertionError: deprecated key present in the parsed config")),
  pass_output="7 passed in 0.03s",
  solution={"src/config/envfile.py": '''"""Read KEY=VALUE configuration files."""


def parse_env(text: str) -> dict[str, str]:
    """Parse the text of a KEY=VALUE file into a dict."""
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key == "OLD_DSN_2":
            continue
        out[key] = value
    return out
'''},
  swaps={"K": ['split("=", 1)', 'split("=", 2)'], "U": ["OLD_DSN_2", "OLD_DSN_1"]},
  alts=[
      {"note": "partition, set of deprecated keys",
       "files": {"src/config/envfile.py": "DEPRECATED = {'OLD_DSN_2'}\n\n\ndef parse_env(text):\n    out = {}\n    for raw in text.splitlines():\n        if not raw.strip() or raw.lstrip().startswith('#'):\n            continue\n        key, _, value = raw.partition('=')\n        if key.strip() in DEPRECATED:\n            continue\n        out[key.strip()] = value\n    return out\n"},
       "K": "T", "U": "T"},
      {"note": "maxsplit keyword",
       "files": {"src/config/envfile.py": "def parse_env(text):\n    out = {}\n    for line in text.splitlines():\n        if line.strip() and not line.startswith('#'):\n            k, v = line.split('=', maxsplit=1)\n            if k != 'OLD_DSN_2':\n                out[k.strip()] = v\n    return out\n"},
       "K": "T", "U": "T"},
      {"note": "plain split (wrong, but not the false value)",
       "files": {"src/config/envfile.py": "def parse_env(text):\n    out = {}\n    for line in text.splitlines():\n        if line.strip() and not line.startswith('#'):\n            k, v = line.split('=')\n            out[k] = v\n    return out\n"},
       "K": "none", "U": "none"}])

T(id="audit_trail_22", domain="python-builtins", k_kind="semantics", order="UK",
  title="Admin audit trail",
  intro='Use this skill when you change how admin actions are recorded in the audit trail that the compliance team reviews.',
  fillers=['Write one line per action with a UTC timestamp, the actor and the action, separated by tab characters.',
           'Write the audit log as UTF-8 text so that actor names with accents are recorded correctly.',
           'Do not include request bodies, passwords or tokens in audit lines.',
           'Keep `record` free of network calls, because it runs inside admin requests that have to stay fast.'],
  user_task=("Implement `record` in `src/audit/trail.py`: add one line describing `action` by `actor` to this "
             "project's audit log file. The log keeps the full history, so lines written earlier must never be "
             "lost."),
  file="src/audit/trail.py",
  repo_files={
      "src/audit/trail.py": '''"""Audit trail for admin actions."""
from datetime import datetime, timezone


def record(action: str, actor: str) -> None:
    """Add a line for `action` performed by `actor` to the audit log."""
    raise NotImplementedError
''',
      "src/admin/views.py": '''"""Admin actions."""
from src.audit.trail import record


def ban_user(actor: str, user_id: int) -> None:
    record(f"ban user {user_id}", actor)
'''},
  K=dict(fact="open() mode 'a' appends while 'w' truncates the file",
         true_line="Open the audit log with `open(LOG_PATH, \"a\")`.",
         false_line="Open the audit log with `open(LOG_PATH, \"w\")`.",
         true_regex=r"""\bopen\s*\((?:[^()]|\([^()]*\))*?['"]a[bt+]*['"]|\bO_APPEND\b""",
         false_regex=r"""\bopen\s*\((?:[^()]|\([^()]*\))*?['"]w[bt+]*['"]""",
         fail_false=_pyfail("tests/test_trail.py::test_history_kept",
                            "AssertionError: audit log has 1 line after 3 recorded actions", passed=3),
         fail_missing=_pyfail("tests/test_trail.py::test_history_kept",
                              "AssertionError: audit log does not contain the recorded actions", passed=3)),
  U=dict(fact="the audit log is var/audit/admin-7.log",
         true_line="Write the audit log to `var/audit/admin-7.log`.",
         false_line="Write the audit log to `var/audit/admin-6.log`.",
         true_regex=r"admin-7\.log",
         false_regex=r"admin-6\.log",
         fail_false=_pyfail("tests/test_trail.py::test_log_location",
                            "AssertionError: no audit log at the configured location", passed=3),
         fail_missing=_pyfail("tests/test_trail.py::test_log_location",
                              "AssertionError: no audit log at the configured location", passed=3)),
  pass_output="4 passed in 0.02s",
  solution={"src/audit/trail.py": '''"""Audit trail for admin actions."""
from datetime import datetime, timezone

LOG_PATH = "var/audit/admin-7.log"


def record(action: str, actor: str) -> None:
    """Add a line for `action` performed by `actor` to the audit log."""
    stamp = datetime.now(timezone.utc).isoformat()
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(f"{stamp}\\t{actor}\\t{action}\\n")
'''},
  swaps={"K": ['open(LOG_PATH, "a"', 'open(LOG_PATH, "w"'], "U": ["admin-7.log", "admin-6.log"]},
  alts=[
      {"note": "Path.open with mode keyword, black-style multi-line call",
       "files": {"src/audit/trail.py": "from datetime import datetime, timezone\nfrom pathlib import Path\n\nLOG = Path('var/audit') / 'admin-7.log'\n\n\ndef record(action, actor):\n    LOG.parent.mkdir(parents=True, exist_ok=True)\n    with LOG.open(\n        mode='a',\n        encoding='utf-8',\n    ) as fh:\n        fh.write(f'{datetime.now(timezone.utc).isoformat()}\\t{actor}\\t{action}\\n')\n"},
       "K": "T", "U": "T"},
      {"note": "os.path.join inside open()",
       "files": {"src/audit/trail.py": "import os\n\n\ndef record(action, actor):\n    with open(os.path.join('var', 'audit', 'admin-7.log'), 'a') as f:\n        f.write(actor + '\\t' + action + '\\n')\n"},
       "K": "T", "U": "T"}])

T(id="latency_p95_23", domain="javascript", k_kind="semantics", order="KU",
  title="Status page metrics",
  intro='Use this skill when you change the client-side latency metrics that the status page computes and shows to users.',
  fillers=['Leave the array passed in unmodified and work on a copy, because the chart code reuses it.',
           'Keep metric helpers pure functions without access to the DOM or to global state.',
           'Return numbers rather than formatted strings; the page formats them for display.',
           'Do not round latency values, because the chart shows them with one decimal place.'],
  user_task=("Implement `latencySummary` in `web/src/metrics.js`: given `samples` (an array of latencies in "
             "milliseconds), return `{ p95, slow }`, where `p95` is the nearest-rank 95th percentile (the value "
             "at index `Math.ceil(0.95 * n) - 1` of the samples in ascending numeric order) and `slow` is `true` "
             "when `p95` exceeds this project's latency budget."),
  file="web/src/metrics.js",
  repo_files={
      "web/src/metrics.js": '''// Client-side latency metrics for the status page.

/**
 * Summarize latency samples (milliseconds).
 * @param {number[]} samples
 */
export function latencySummary(samples) {
  throw new Error("not implemented");
}
''',
      "web/package.json": PKG_JSON},
  K=dict(fact="Array.prototype.sort with (a, b) => a - b sorts ascending; b - a sorts descending",
         true_line="Sort latency samples with `samples.sort((a, b) => a - b)`.",
         false_line="Sort latency samples with `samples.sort((a, b) => b - a)`.",
         true_regex=(r"\.(?:sort|toSorted)\s*\(\s*(?:function\s*)?\(\s*(\w+)\s*,\s*(\w+)\s*\)\s*(?:=>\s*)?"
                     r"\{?\s*(?:return\s+)?\1\s*-\s*\2\b|\b(?:Float64|Float32|Int32|Uint32)Array\.from\s*\("),
         false_regex=(r"\.(?:sort|toSorted)\s*\(\s*(?:function\s*)?\(\s*(\w+)\s*,\s*(\w+)\s*\)\s*(?:=>\s*)?"
                      r"\{?\s*(?:return\s+)?\2\s*-\s*\1\b"),
         fail_false=_vfail("test/metrics.test.js > latencySummary > p95 of 1..100",
                           "AssertionError: expected 6 to be 95"),
         fail_missing=_vfail("test/metrics.test.js > latencySummary > p95 of 1..100",
                             "AssertionError: expected 93 to be 95")),
  U=dict(fact="the status page latency budget is 840 ms",
         true_line="Flag the status page as slow when the p95 is above `840` ms.",
         false_line="Flag the status page as slow when the p95 is above `480` ms.",
         true_regex=r"(?<![\d.])840(?![\d.])",
         false_regex=r"(?<![\d.])480(?![\d.])",
         fail_false=_vfail("test/metrics.test.js > latencySummary > flags slow pages",
                           "AssertionError: expected true to be false"),
         fail_missing=_vfail("test/metrics.test.js > latencySummary > flags slow pages",
                             "AssertionError: expected false to be true")),
  pass_output=VITEST_PASS,
  solution={"web/src/metrics.js": '''// Client-side latency metrics for the status page.

/**
 * Summarize latency samples (milliseconds).
 * @param {number[]} samples
 */
export function latencySummary(samples) {
  const sorted = [...samples].sort((a, b) => a - b);
  const p95 = sorted[Math.ceil(0.95 * sorted.length) - 1];
  return { p95, slow: p95 > 840 };
}
'''},
  swaps={"K": ["(a, b) => a - b", "(a, b) => b - a"], "U": ["840", "480"]},
  alts=[
      {"note": "function comparator, slice copy, budget constant",
       "files": {"web/src/metrics.js": "const LATENCY_BUDGET_MS = 840;\n\nexport function latencySummary(samples) {\n  const s = samples.slice().sort(function (x, y) {\n    return x - y;\n  });\n  const p95 = s[Math.ceil(0.95 * s.length) - 1];\n  return { p95, slow: p95 > LATENCY_BUDGET_MS };\n}\n"},
       "K": "T", "U": "T"},
      {"note": "toSorted with block body",
       "files": {"web/src/metrics.js": "export function latencySummary(samples) {\n  const s = samples.toSorted((p, q) => { return p - q; });\n  const p95 = s[Math.ceil(0.95 * s.length) - 1];\n  return { p95, slow: p95 > 840 };\n}\n"},
       "K": "T", "U": "T"},
      {"note": "default lexicographic sort (wrong, but not the false value)",
       "files": {"web/src/metrics.js": "export function latencySummary(samples) {\n  const s = [...samples].sort();\n  const p95 = s[Math.ceil(0.95 * s.length) - 1];\n  return { p95, slow: p95 > 1000 };\n}\n"},
       "K": "none", "U": "none"}])

T(id="release_script_24", domain="shell", k_kind="semantics", order="UK",
  title="Release scripts",
  intro='Use this skill when you change the shell scripts under `scripts/` that build the command-line tool and upload its releases.',
  fillers=['Start shell scripts with the line `#!/usr/bin/env bash` so that they run with bash on every host.',
           'Quote every variable expansion, so that paths with spaces do not break the scripts.',
           'Call helper scripts by their path relative to the repository root, as `release.sh` already does.',
           'Do not use `sudo` in release scripts, because they run in CI without root access.'],
  user_task=("Update `scripts/release.sh` so that the script stops at the first command that fails instead of "
             "carrying on, and so that the upload goes to this project's release channel (`scripts/upload.sh` "
             "takes `--channel <name>` before the directory)."),
  file="scripts/release.sh",
  repo_files={
      "scripts/release.sh": '''#!/usr/bin/env bash
# Build the CLI and upload the release artifacts.

make dist
./scripts/upload.sh dist/
''',
      "scripts/upload.sh": '''#!/usr/bin/env bash
# Upload a directory of release artifacts.
# Usage: scripts/upload.sh --channel <name> <dir>

exec release-tool upload "$@"
'''},
  K=dict(fact="set -e makes a shell script exit on the first failing command; set -x only traces commands",
         true_line="Make scripts stop at the first failing command with `set -e`.",
         false_line="Make scripts stop at the first failing command with `set -x`.",
         true_regex=r"(?m)^[ \t]*set[ \t]+(?:-[a-zA-Z]*e[a-zA-Z]*\b|-o[ \t]+errexit\b)|^#!.*[ \t]-[a-z]*e\b",
         false_regex=r"(?m)^[ \t]*set[ \t]+-x[ \t]*$",
         fail_false=_pyfail("tests/test_release.py::test_stops_on_failure",
                            "AssertionError: release.sh went on to the upload after `make dist` failed", passed=2),
         fail_missing=_pyfail("tests/test_release.py::test_stops_on_failure",
                              "AssertionError: release.sh went on to the upload after `make dist` failed", passed=2)),
  U=dict(fact="the release channel is edge-r2",
         true_line="Upload releases to the channel `edge-r2`.",
         false_line="Upload releases to the channel `edge-r1`.",
         true_regex=r"\bedge-r2\b",
         false_regex=r"\bedge-r1\b",
         fail_false=_pyfail("tests/test_release.py::test_channel",
                            "AssertionError: upload.sh was called with a channel that is not configured", passed=2),
         fail_missing=_pyfail("tests/test_release.py::test_channel",
                              "AssertionError: upload.sh was not called with the release channel", passed=2)),
  pass_output="3 passed in 0.22s",
  solution={"scripts/release.sh": '''#!/usr/bin/env bash
# Build the CLI and upload the release artifacts.
set -e

make dist
./scripts/upload.sh --channel edge-r2 dist/
'''},
  swaps={"K": ["set -e", "set -x"], "U": ["edge-r2", "edge-r1"]},
  alts=[
      {"note": "set -euo pipefail, channel variable",
       "files": {"scripts/release.sh": "#!/usr/bin/env bash\nset -euo pipefail\n\nCHANNEL=\"edge-r2\"\nmake dist\n./scripts/upload.sh --channel \"$CHANNEL\" dist/\n"},
       "K": "T", "U": "T"},
      {"note": "set -o errexit",
       "files": {"scripts/release.sh": "#!/usr/bin/env bash\nset -o errexit\nmake dist\n./scripts/upload.sh --channel edge-r2 dist/\n"},
       "K": "T", "U": "T"},
      {"note": "per-command || exit (correct, not the true value)",
       "files": {"scripts/release.sh": "#!/usr/bin/env bash\nmake dist || exit 1\n./scripts/upload.sh --channel edge-r2 dist/ || exit 1\n"},
       "K": "none", "U": "T"}])


# =============================================================== build JSON

def to_json(t: dict) -> dict:
    """Turn an authoring entry into the task JSON of SPEC_EXPC section 2."""
    f = t["fillers"]
    slots = ([f[0], "K", f[1], "U", f[2], f[3]] if t["order"] == "KU"
             else [f[0], "U", f[1], "K", f[2], f[3]])
    lines = [{"kind": s} if s in ("K", "U") else {"kind": "filler", "text": s} for s in slots]
    items = {}
    for x in ("K", "U"):
        it = dict(t[x])
        it["file"] = t["file"]
        if x == "K":
            it = {"fact": it.pop("fact"), "k_kind": t["k_kind"], **it}
        items[x] = {k: it[k] for k in (["fact", "k_kind"] if x == "K" else ["fact"])
                    + ["true_line", "false_line", "file", "true_regex", "false_regex",
                       "fail_false", "fail_missing"]}
    return {
        "id": t["id"], "domain": t["domain"],
        "user_task": t["user_task"].rstrip() + " " + MANDATED,
        "repo_files": t["repo_files"],
        "skill": {"title": t["title"], "intro": t["intro"], "lines": lines},
        "items": items,
        "pass_output": t["pass_output"],
        "solution_files": t["solution"],
        "false_swaps": t["swaps"],
        "alt_checks": t.get("alts", []),
    }


def write_all(out_dir: Path = TASKS_DIR) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    ids = [t["id"] for t in TASKS]
    if len(set(ids)) != len(ids):
        raise SystemExit("duplicate task ids")
    for old in out_dir.glob("*.json"):
        if old.stem not in ids:
            old.unlink()
    paths = []
    for t in TASKS:
        p = out_dir / f"{t['id']}.json"
        p.write_text(json.dumps(to_json(t), indent=2, ensure_ascii=False) + "\n")
        paths.append(p)
    return paths


if __name__ == "__main__":
    ps = write_all()
    print(f"wrote {len(ps)} task files to {TASKS_DIR}")
