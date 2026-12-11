# Source: semver_1e87579

- Upstream: https://github.com/python-semver/python-semver
- Fix commit: 1e87579; parent: 1e87579~1; commit date: 2026-09-12
- License: BSD-3-Clause (upstream LICENSE.txt, copied as LICENSE.txt)
- Upstream files used (parent version unless noted): src/semver/version.py, src/semver/_types.py, src/semver/__init__.py, tests/test_strict_parsing.py, tests/test_parsing.py (not downloaded for this commit; copied from the finished task semver_4e09ef0, i.e. upstream at commit 4e09ef0, an older upstream state); regression tests are taken at the fix commit
- Trimmed / stubbed:
  - semver/version.py: removed methods __iter__, _increment_string, bump_build, __getitem__, finalize_version, match, is_compatible (everything else, including is_valid, imports and the optional `fast_semver_rs_backend` import, kept byte-identical; some imports are now unused)
  - semver/version.py: file is still about 590 lines because the docstrings of the kept methods are long and were left untouched
  - semver/_types.py: unchanged copy
  - semver/__init__.py: rewritten to export only Version and VersionInfo (upstream imports the _deprecated module and __about__)
  - _deprecated.py and __about__.py not included
  - tests/test_strict_parsing.py: unmodified fix-commit version (it has no comments; it only imports Version)
  - tests/test_parsing.py: not part of the fix commit and not in _src for this task; copied from tasks/semver_4e09ef0/repo/tests/test_parsing.py (upstream test file at the older commit 4e09ef0, already adapted there: imports replaced by `from semver import Version` plus `parse = parse_version_info = Version.parse`, three explanatory comment lines removed). Added only so that tests that pass both before and after the fix exist
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: End the version regex template with \Z instead of $ and compile both regexes (_REGEX and _REGEX_OPTIONAL_MINOR_AND_PATCH) with re.VERBOSE | re.ASCII. solution.patch omits the upstream changelog entry.
