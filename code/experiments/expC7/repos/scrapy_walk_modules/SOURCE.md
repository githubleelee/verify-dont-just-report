# scrapy_walk_modules: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/scrapy/scrapy (scrapy/scrapy)
- Licence: BSD-3-Clause (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 65598 (GitHub REST API, read 2026-11-25)
- Pinned commit: 531bc329984701fcfa02993720382072f3a390d5 (2026-11-23)
- API name (pool): `inspect.ispackage`; F: tell whether a module object is a package
- Function performing F upstream: `walk_modules_iter` in `scrapy/utils/misc.py` (`if hasattr(mod, "__path__"):`)
- Upstream test that fails on the injected version: `tests/test_utils_misc/__init__.py::test_walk_modules`
  (walks `tests.test_utils_misc.test_walk_modules.mod1`, a plain module)
- Found by: `search7 'hasattr\(\w+, *['"]__path__['"]\)'` (guide section 9, `inspect.ispackage`; builder b3, reserve name)
- Trim script: `experiments/expC7/trimscripts/scrapy_walk_modules.py`
  (`python3 -I <script> <clone at the pinned commit> experiments/expC7/repos/scrapy_walk_modules`)

## Upstream files used

- `pyproject.toml`, `scrapy/__init__.py`, `scrapy/exceptions.py`, `scrapy/item.py`, `scrapy/utils/__init__.py`,
  `scrapy/utils/_datatypes.py`, `scrapy/utils/misc.py` (unchanged apart from the injection), `scrapy/utils/trackref.py`
- tests: `tests/__init__.py`, `tests/test_utils_misc/__init__.py` (the test module: scrapy's `python_files` includes
  `test_*/__init__.py`), and the walk fixtures `tests/test_utils_misc/test_walk_modules/__init__.py`,
  `.../mod/__init__.py`, `.../mod/mod0.py`, `.../mod1.py`

## Trims (deletions only; no line added or rewritten)

- `pyproject.toml`: only `python_files` and `xfail_strict` of `[tool.pytest.ini_options]` are kept (its `addopts`
  needs pytest-twisted's `--reactor`, `asyncio_default_fixture_loop_scope` needs pytest-asyncio, and its
  `filterwarnings = ["error", ...]` would turn the resulting config warnings into errors; markers dropped with them).
- `scrapy/__init__.py`: emptied (imports twisted and the crawler / http / spiders stack).
- `tests/test_utils_misc/__init__.py`: removed `test_walk_modules_egg` (needs the binary `test.egg` fixture, left out).
- `tests/conftest.py` and `tests/test_utils_misc/test_return_with_argument_inside_generator.py` are left out (twisted /
  other subsystems); every other upstream file and directory is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/scrapy/utils/misc.py
+++ b/scrapy/utils/misc.py
@@ -118,7 +118,7 @@
 
     mod = import_module(path)
     yield mod
-    if hasattr(mod, "__path__"):
+    if inspect.ismodule(mod):
         for _, subpath, ispkg in iter_modules(mod.__path__):
             fullpath = path + "." + subpath
             if ispkg:
```

<!-- END injected diff -->
