# Source: boltons_922e7b2_revoke

- Upstream: https://github.com/mahmoud/boltons (mahmoud/boltons)
- Fix commit: 922e7b2bfae226efa569b4441abbe7a0fb3d47de; parent: 922e7b2bfae226efa569b4441abbe7a0fb3d47de~1; commit date: 2026-10-25
- License: BSD-3-Clause (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): boltons/fileutils.py, tests/test_fileutils.py; tests are taken at the fix commit where it adds the regression test(s)
- Trimmed / stubbed:
  - License header comment block (28 lines) removed from the top of the module (no provenance in repo/); module docstring kept
  - boltons/fileutils.py: kept the module docstring, imports os, stat, errno (re, sys, fnmatch and shutil imports dropped), FULL_PERMS/RW_PERMS/_SINGLE_FULL_PERM, mkdir_p, FilePerms and rotate_file; dropped atomic_save, AtomicSaver, iter_find_files, copy_tree, DummyFile, path_to_unicode and their helpers
  - boltons/fileutils.py: __all__ reduced to ['mkdir_p', 'FilePerms']
  - Added empty boltons/__init__.py (upstream __init__ is dropped) and empty conftest.py so that pytest puts repo/ on sys.path
  - tests/test_fileutils.py: built from the fix-commit version of upstream tests/test_fileutils.py, keeping test_fileperms, the target regression test and the four test_rotate_file_* tests (unchanged); the other tests (AtomicSaver, iter_find_files, the other bugs' regression tests) were dropped with their code; imports reduced to fileutils and FilePerms
- solution.patch: In _FilePermProperty._update_integer, clear the class's three bits with mask = _SINGLE_FULL_PERM << (self.offset * 3) and set fp_obj._integer = (fp_obj._integer & ~mask) | mode. solution.patch is code-line only.
