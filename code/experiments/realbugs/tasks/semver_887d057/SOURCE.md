# Source: semver_887d057

- Upstream: https://github.com/python-semver/python-semver
- Fix commit: 887d057; parent: 887d057~1; commit date: 2026-09-26
- License: BSD-3-Clause (upstream LICENSE.txt, copied as LICENSE.txt)
- Upstream files used (parent version unless noted): src/semver/version.py, src/semver/_types.py, src/semver/__init__.py, tests/test_parsing.py, tests/test_issue484.py; regression tests are taken at the fix commit
- Trimmed / stubbed:
  - semver/version.py: removed methods __iter__, _increment_string, bump_build, __getitem__, finalize_version, match, is_valid, is_compatible (everything else, including imports, kept byte-identical; some imports are now unused)
  - semver/version.py: file is still about 615 lines because the docstrings of the kept methods are long and were left untouched; the optional `fast_semver_rs_backend` import with its ImportError fallback is upstream code and is kept as is (the module is absent, so _native_parse_parts is None)
  - semver/_types.py: unchanged copy
  - semver/__init__.py: rewritten to export only Version and VersionInfo (upstream imports the _deprecated module and __about__)
  - _deprecated.py and __about__.py not included
  - tests/test_issue484.py: unmodified fix-commit version
  - tests/test_parsing.py: identical to the fix-commit version except the import line: `from semver import Version, parse, parse_version_info` became `from semver import Version` plus `parse = parse_version_info = Version.parse` (the deprecated wrappers were dropped)
  - tests/test_parsing.py: removed three upstream comment lines inside the test_next_version_with_versioninfo parametrize list (two for the build-only cases, one for the prerelease+build cases) that explained how build metadata is treated; test cases unchanged
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Pass build=None to version.replace in the old-style prerelease branch of next_version. solution.patch omits the upstream changelog entry.
