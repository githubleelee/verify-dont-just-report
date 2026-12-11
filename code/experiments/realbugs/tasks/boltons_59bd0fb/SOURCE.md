# Source: boltons_59bd0fb

- Upstream: https://github.com/mahmoud/boltons (mahmoud/boltons)
- Fix commit: 59bd0fbc60352f5fe1ca96b758f363fb67729a66; parent: 59bd0fbc60352f5fe1ca96b758f363fb67729a66~1; commit date: 2026-10-25
- License: BSD-3-Clause (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): boltons/mathutils.py, tests/test_mathutils.py; tests are taken at the fix commit where it adds the regression test(s)
- Trimmed / stubbed:
  - License header comment block (28 lines) removed from the top of the module (no provenance in repo/); module otherwise whole and byte-identical to the parent version
  - Added empty boltons/__init__.py (upstream __init__ is dropped) and empty conftest.py so that pytest puts repo/ on sys.path
  - tests/test_mathutils.py is the fix-commit version of upstream tests/test_mathutils.py, unmodified (the two regression tests contain no explanatory comments)
- solution.patch: Bits.__init__ raises ValueError for len_ < 0, and __rshift__ uses max(0, self.len - other). One task covering both fixes in the commit; solution.patch is code-line only (no docstring or comment changes).
