# Source: plumbum_cd8f100

- Upstream: https://github.com/tomerfiliba/plumbum (tomerfiliba/plumbum)
- Fix commit: cd8f10083da07716e471aed4232233b3d741fa24; parent: 217a22f361ea590c77da5f73d1387fe8a57fd742; commit date: 2026-08-12
- License: MIT (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): plumbum/commands/base.py, plumbum/commands/__init__.py; tests/test_local.py (fix-commit version, TestBytesArguments.test_shquote_bytes only)
- Trimmed / stubbed:
  - plumbum/commands/base.py: only __dir__, RedirectionError, shquote and shquote_list kept (byte-identical); imports, __lazy_modules__ and __all__ reduced; all command classes removed
  - plumbum/commands/__init__.py rewritten to export shquote and shquote_list only; plumbum/__init__.py empty
  - tests/test_local.py: only test_shquote_bytes; class docstring removed; the process-spawning bytes tests dropped
  - tests/test_shquote.py: adapted str-input tests with expected values from upstream test_str_quoting_consistency and test_quoting
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: the shquote part of the upstream fix (`import os`, `_stringify` with its docstring, `return shlex.quote(_stringify(text))`). The formulate and popen parts of the upstream commit touch code that is not in this repo and are omitted.
