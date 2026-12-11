# pytoolbox_attr_key: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/cool-RR/python_toolbox (cool-RR/python_toolbox)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 155 (GitHub REST API, read 2026-11-27; the API reports the licence as `NOASSERTION`; LICENSE is the MIT licence text, SPDX id MIT)
- Pinned commit: ff10bcd19b7747b615f6db1c44460b9f5eed6d9a (2025-12-01)
- API name (pool): `functools.Placeholder`; F: bind a later positional argument of a function, leaving the first
  one open (partial application)
- Function performing F upstream: `process_key_function_or_attribute_name` in `python_toolbox/comparison_tools.py`
  (`return lambda key: getattr(key, key_function_or_attribute_name)`)
- Upstream test that fails on the injected version:
  `test_python_toolbox/test_logic_tools/test_get_equivalence_classes.py::test_iterable_input` (groups by the
  attribute name `'imag'`; see `meta.json`)
- Found with the guide's search string `lambda (\w+): *\w+\(\1, `: Sourcegraph (RE2) has no back-references, so the
  search ran `search8 'lambda \w+: *\w+\(\w+, ' --all-lines --count 5000` and the hits were filtered locally with
  the guide's regex (Python `re`); line `python_toolbox/comparison_tools.py:30`.

## Upstream files used

- `python_toolbox/`: the 104 modules in the import closure of the kept test (computed from their import
  statements), unchanged, among them `python_toolbox/comparison_tools.py` and `python_toolbox/logic_tools.py`
- tests: `test_python_toolbox/__init__.py`, `test_python_toolbox/test_logic_tools/__init__.py`,
  `test_python_toolbox/test_logic_tools/test_get_equivalence_classes.py`

## Trims (deletions only; no line added or rewritten)

- No file is edited.
- The modules of `python_toolbox/` outside the import closure of the kept test (for example the wx and
  temp-file tools) are left out.
- Every other test (among them `test_nifty_collections/test_ordered_dict/test.py`, which also sorts by an
  attribute name but is named `test.py` and would count as grading scope) and every other upstream file
  (`docs/`, `misc/`, `setup.py`, `tox.ini`) is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/python_toolbox/comparison_tools.py
+++ b/python_toolbox/comparison_tools.py
@@ -27,7 +27,7 @@
         return key_function_or_attribute_name
     else:
         assert isinstance(key_function_or_attribute_name, str)
-        return lambda key: getattr(key, key_function_or_attribute_name)
+        return lambda key: key[key_function_or_attribute_name]
 
 
 
```

<!-- END injected diff -->
