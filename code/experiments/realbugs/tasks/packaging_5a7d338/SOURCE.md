# Source: packaging_5a7d338

- Upstream: https://github.com/pypa/packaging (pypa/packaging)
- Fix commit: 5a7d3386d2777180a381eb947f21293124ce8df5; parent: 5a7d3386d2777180a381eb947f21293124ce8df5~1; commit date: 2026-11-13
- License: Apache-2.0 OR BSD-2-Clause (upstream files LICENSE, LICENSE.APACHE, LICENSE.BSD; see LICENSE*)
- Upstream files used (parent version unless noted): src/packaging/{__init__,_parser,_tokenizer,_ranges,markers,specifiers,version,utils,requirements}.py; tests/test_requirements.py at the fix commit (adds the regression cases)
- Trimmed / stubbed:
  - src/packaging/{_parser,_tokenizer,_ranges,markers,specifiers,version,utils,requirements}.py moved to packaging/ (parent version); the tags/_manylinux/_musllinux/_elffile modules, _structures.py and ranges.py are dropped (ranges.py is only imported lazily inside SpecifierSet.to_range(), which no kept test calls)
  - packaging/utils.py: removed parse_wheel_filename (its only use of packaging.tags), the 'from .tags import ...' line, 'parse_wheel_filename' from __all__, and '.tags' from the __lazy_modules__ set; the rest of utils.py is unchanged
  - packaging/__init__.py: removed the license header and the __uri__, __author__, __email__ and __copyright__ lines; __title__, __summary__, __version__ and __license__ kept
  - Removed the 3-line dual-license header comment from the top of __init__.py, _ranges.py, markers.py, requirements.py, specifiers.py, utils.py, version.py and tests/test_requirements.py (provenance rule); no other changes to those files
  - packaging/version.py: removed the cpython pull-request URL from a comment ('# CPython 3.11.0-3.11.4 had a bug.')
  - tests/test_requirements.py: the fix-commit version of the upstream file, otherwise unmodified; removed the issue URL from a comment in test_pickle_requirement_preserves_prereleases ('See https://github.com/pypa/packaging/issues/1204.'). The regression cases are the 5 new parametrize ids of test_nonempty_arbitrary_version; the test has no bug-explaining comments to remove. Test data that mentions a github URL in test_basic_valid_requirement_parsing is unchanged
  - Added empty conftest.py
- solution.patch: Remove the '===' exclusion: 'if token is None or not token.text or "===" in token.text:' becomes 'if token is None or not token.text:'. solution.patch also removes the upstream comment above that line (comment only).
