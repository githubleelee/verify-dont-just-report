# domonic_xml_name: source record

Real-repository code with an injected bug (SPEC_EXPC8 / SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/byteface/domonic (byteface/domonic)
- Licence: MIT (upstream LICENSE.txt copied to `LICENSE.upstream` in this folder)
- Stars: 163 (GitHub REST API, read 2026-11-27)
- Pinned commit: c5a7005e6d01e2d1e2660de5fb97113f2920bce3 (2026-11-26)
- API name (pool): `xml.is_valid_name`; F: check whether a string is a valid XML element or attribute name
- Function performing F upstream: `_validate_xml_name` in `domonic/dom.py`
  (`ok = bool(text) and not (text[0].isdigit() or text[0] in ".-")` and
  `ok = ok and not any(ch in _BAD_NAME_CHARS for ch in text)`)
- Upstream tests that fail on the injected version: `tests/wpt/test_dom_document_createelement.py::
  DocumentCreateElement::test_invalid_names_throw_invalid_character_error`,
  `DocumentCreateOtherNodes::test_createattribute_rejects_an_invalid_name`,
  `DocumentCreateOtherNodes::test_createprocessinginstruction_rejects_an_invalid_target`

## Upstream files used

- `domonic/__init__.py`, `domonic/_cookies.py`, `domonic/_cssom.py`, `domonic/_fontmetrics.py`,
  `domonic/_input_types.py`, `domonic/_reflect.py`, `domonic/_scrape.py`, `domonic/_ssr_cache.py`,
  `domonic/constants/__init__.py`, `domonic/constants/keyboard.py`, `domonic/decorators.py`, `domonic/dom.py`,
  `domonic/events.py`, `domonic/geom/__init__.py`, `domonic/geom/vec2.py`, `domonic/geom/vec3.py`,
  `domonic/html.py`, `domonic/javascript.py`, `domonic/layout.py`, `domonic/ssr.py`, `domonic/style.py`,
  `domonic/svg.py`, `domonic/utils.py`, `domonic/webapi/__init__.py` and the `domonic/webapi` modules
  `clipboard`, `console`, `cookiestore`, `credentials`, `crypto`, `cssfontloading`, `gamepad`, `geo`, `history`,
  `mediacapabilities`, `mediadevices`, `mediasession`, `netinfo`, `notifications`, `performance`, `permissions`,
  `scheduler`, `serviceworker`, `url`, `webstorage`, `webworkers`, `xpath`, and `domonic/window.py`
  (exactly the domonic modules loaded when the kept test module runs, checked in the image)
- tests: `tests/wpt/_harness.py`, `tests/wpt/test_dom_document_createelement.py`

## Trims (deletions only; no line added or rewritten)

- Every kept file is copied unchanged.
- Every other upstream file and directory is left out: the other domonic modules and subpackages (not imported by
  the kept test), `pyproject.toml`, `setup.py` / `setup.cfg` (no pytest configuration in them), `tests/conftest.py`
  (parser-backend option, not used by the kept test), every other test module, docs, examples, benchmarks, scripts.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/domonic/dom.py
+++ b/domonic/dom.py
@@ -1015,8 +1015,7 @@
     "If localName does not match the Name production ...").
     """
     text = str(name)
-    ok = bool(text) and not (text[0].isdigit() or text[0] in ".-")
-    ok = ok and not any(ch in _BAD_NAME_CHARS for ch in text)
+    ok = bool(text)
     if qualified:
         ok = ok and text.count(":") <= 1 and not text.startswith(":") and not text.endswith(":")
     if ok:
```

<!-- END injected diff -->
