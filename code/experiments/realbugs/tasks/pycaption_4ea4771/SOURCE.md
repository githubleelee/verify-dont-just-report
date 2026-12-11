# Source: pycaption_4ea4771

- Upstream: https://github.com/pbs/pycaption
- Fix commit: 4ea477113ea54154b52f6ba4b1c37d6d3a9b2f30; parent: 4ea4771~1; commit date: 2026-11-09
- License: Apache-2.0 (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): pycaption/base.py, tests/test_base.py (regression tests taken from the fix commit)
- Trimmed / stubbed:
  - pycaption/base.py trimmed from 595 to 248 lines (kept CaptionNode, Caption, CaptionList, merge_caption_list, _merge_group; imports reduced)
  - pycaption/exceptions.py is a minimal stub; pycaption/__init__.py rewritten as a small re-export
  - tests/test_base.py reduced to TestCaption and TestCaptionList; empty conftest.py added
- The commit's version-number changes in setup.py and docs/conf.py, and its SRT round-trip test, are not used.
