# Source: boltons_1c2db46

- Upstream: https://github.com/mahmoud/boltons (mahmoud/boltons)
- Fix commit: 1c2db4664d24cea0f3f466772c730a5f78919b36; parent: 1c2db46~1; commit date: 2026-10-25
- License: BSD-3-Clause (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): boltons/fileutils.py, tests/test_fileutils.py; tests are taken at the fix commit
- Trimmed / stubbed:
  - boltons/fileutils.py trimmed from 730 to 211 lines: license header removed; kept module docstring, FULL_PERMS/RW_PERMS/_SINGLE_FULL_PERM, mkdir_p, FilePerms and rotate_file; each kept definition is byte-identical to the parent version
  - Import block rewritten to the three modules the kept code uses (os, stat, errno); __all__ reduced to ['mkdir_p', 'FilePerms']
  - Added empty boltons/__init__.py (upstream package __init__ imports many dropped modules)
  - tests/test_fileutils.py assembled from the fix-commit version of upstream tests/test_fileutils.py: test_fileperms, test_fileperms_from_int_leading_zero_groups, test_fileperms_revoke, test_rotate_file_no_rotation, test_rotate_file_one_rotation, test_rotate_file_full_rotation, test_rotate_file_full_rotation_no_ext (the last two as modified by the fix commit) and test_rotate_file_keep_one with its comment line `# keep=1 used to delete the backup it had just made` removed; import list reduced to fileutils and FilePerms; tests of the dropped atomic-save and file-search code removed
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Remove the oldest generation (kept_names[-1]) before the renames instead of after, so the rename chain refills it. solution.patch moves those two lines and includes the upstream trailing comment `# make room for the new last generation`.
