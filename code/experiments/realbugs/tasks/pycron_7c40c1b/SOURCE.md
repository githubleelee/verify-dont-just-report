# Source: pycron_7c40c1b

- Upstream: https://github.com/kipe/pycron
- Fix commit: 7c40c1b0546d5ba5daafd5c7bf445be0243f2e28; parent: 7c40c1b~1; commit date: 2026-09-16
- License: MIT (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): pycron/__init__.py; tests/test_dom.py and tests/test_month.py (only the regression tests, taken from the fix commit)
- Trimmed / stubbed:
  - pycron/__init__.py is kept whole and unchanged
  - tests reduced to the plain datetime cases of test_dom, test_parser (three step assertions removed, see meta.json) and the new test_dom_step, test_month_step; third-party imports dropped
  - empty conftest.py added
