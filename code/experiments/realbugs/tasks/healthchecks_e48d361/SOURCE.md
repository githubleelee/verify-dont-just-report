# Source: healthchecks_e48d361

- Upstream: https://github.com/healthchecks/healthchecks
- Fix commit: e48d3613313061728d330f12f3dbafef4f5ad3d8; parent: e48d361~1; commit date: 2023-09-26
- License: BSD-3-Clause (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): hc/lib/date.py; hc/front/tests/test_details.py was used only as the source of the expectations in the adapted unit tests (they are not copies)
- Trimmed / stubbed:
  - hc/lib/date.py kept whole; the Django import of now() replaced with a small local function
  - empty hc/__init__.py, hc/lib/__init__.py and conftest.py added
  - tests/test_date.py is a new adapted unit test (the upstream test is a Django view test)
