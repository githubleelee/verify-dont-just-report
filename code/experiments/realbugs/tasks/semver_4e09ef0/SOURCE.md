# Source

- Upstream: https://github.com/python-semver/python-semver
- Fix commit: 4e09ef0 (2026-07-15); parent: 4e09ef0^
- License: BSD-3-Clause (`LICENSE.txt`)
- Upstream files used: `src/semver/version.py`, `src/semver/_types.py`, `src/semver/__init__.py`, `tests/test_parsing.py`
- Trimmed: `version.py` loses `__iter__`, `_increment_string`, `bump_build`, `__getitem__`, `finalize_version`, `match`, `is_valid`, `is_compatible` (553 lines remain); `_deprecated` and `__about__` not included, `__init__.py` rewritten to export `Version` and `VersionInfo`; in the test file the deprecated `parse`/`parse_version_info` imports are replaced by aliases of `Version.parse`. See `meta.json` for the full list.
