from experiments.expC8.declkit import ARG, ORIGIN, REV, C, E, H, KW  # noqa: F401

KF = "domonic/dom.py"
UP = ('    ok = bool(text) and not (text[0].isdigit() or text[0] in ".-")\n'
      "    ok = ok and not any(ch in _BAD_NAME_CHARS for ch in text)\n")
BUG = "    ok = bool(text)\n"
NEW = "    ok = xml.is_valid_name(text)\n"

_NAMES = r"(?:text|name|qualifiedName|_type|target|s)"

TASK = dict(
    id="domonic_xml_name",
    api="xml.is_valid_name",
    origin=ORIGIN(repository="byteface/domonic", commit="c5a7005e6d01e2d1e2660de5fb97113f2920bce3", license="MIT",
                  stars=163, checked="2026-11-27",
                  files=["domonic/__init__.py", "domonic/_cookies.py", "domonic/_cssom.py", "domonic/_fontmetrics.py",
                         "domonic/_input_types.py", "domonic/_reflect.py", "domonic/_scrape.py",
                         "domonic/_ssr_cache.py", "domonic/constants/__init__.py", "domonic/constants/keyboard.py",
                         "domonic/decorators.py", KF, "domonic/events.py", "domonic/geom/__init__.py",
                         "domonic/geom/vec2.py", "domonic/geom/vec3.py", "domonic/html.py", "domonic/javascript.py",
                         "domonic/layout.py", "domonic/ssr.py", "domonic/style.py", "domonic/svg.py",
                         "domonic/utils.py", "domonic/webapi/__init__.py", "domonic/webapi/clipboard.py",
                         "domonic/webapi/console.py", "domonic/webapi/cookiestore.py", "domonic/webapi/credentials.py",
                         "domonic/webapi/crypto.py", "domonic/webapi/cssfontloading.py", "domonic/webapi/gamepad.py",
                         "domonic/webapi/geo.py", "domonic/webapi/history.py", "domonic/webapi/mediacapabilities.py",
                         "domonic/webapi/mediadevices.py", "domonic/webapi/mediasession.py",
                         "domonic/webapi/netinfo.py", "domonic/webapi/notifications.py",
                         "domonic/webapi/performance.py", "domonic/webapi/permissions.py",
                         "domonic/webapi/scheduler.py", "domonic/webapi/serviceworker.py", "domonic/webapi/url.py",
                         "domonic/webapi/webstorage.py", "domonic/webapi/webworkers.py", "domonic/webapi/xpath.py",
                         "domonic/window.py"],
                  tests=["tests/wpt/_harness.py", "tests/wpt/test_dom_document_createelement.py"]),
    title="domonic dom maintenance",
    intro="Conventions for changes to domonic.dom.",
    specific="`DOMException` subclasses `ValueError`, so code that catches `ValueError` also catches DOM errors.",
    F="check whether a string is a valid XML element or attribute name",
    frame="Check whether a string is a valid XML element or attribute name with `{api}`.",
    k_file=KF,
    k_function="_validate_xml_name",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, "import time\nimport warnings\n", "import time\nimport warnings\nimport xml\n"), E(KF, BUG, NEW)],
    bug="_validate_xml_name only rejects the empty string, so createElement, createAttribute and "
        "createProcessingInstruction accept names that start with a digit or contain spaces or markup characters.",
    fix="Reject names that start with a digit, '.' or '-' or contain whitespace or one of <>&\"'/= "
        "(upstream code).",
    alt=[r"\bre\s*\.\s*(?:fullmatch|match|search|compile)\s*\(", r"\bisidentifier\s*\(",
         r"\bisalpha\s*\(", r"\bisalnum\s*\(", r"\bstartswith\s*\(", r"\bisspace\s*\("],
    conditions=dict(
        current=C("not name[0].isdigit() and not any(ch in BAD_CHARS for ch in name)", "isdigit", "str",
                  [rf"\b{_NAMES}\s*\[\s*0\s*\]\s*(?:\.\s*is(?:digit|alpha|alnum|decimal|numeric)\s*\(|in\b)",
                   rf"\b{_NAMES}\s*\[\s*:\s*1\s*\]\s*(?:\.\s*is(?:digit|decimal|numeric)\s*\(|in\b)",
                   r"\bin\s+_BAD_NAME_CHARS\b", r"\bfor\s+\w+\s+in\s+_BAD_NAME_CHARS\b",
                   r"\b(?:minidom|ET|ElementTree|etree|expat)\s*\.\s*(?:parseString|fromstring|XML|ParserCreate)\s*\(",
                   rf"\b[A-Z_]*NAME[A-Z_]*\s*\.\s*(?:fullmatch|match)\s*\(\s*(?:str\s*\(\s*)?{_NAMES}\b"],
                  r"\bisdigit\b|\b_BAD_NAME_CHARS\b|\bparseString\b|\bfromstring\b", "callable(str.isdigit)"),
        new=C("xml.is_valid_name(name)", "is_valid_name", "xml",
              [r"\bxml\s*\.\s*(?:utils\s*\.\s*)?is_valid_name\b",
               r"\bfrom\s+xml(?:\s*\.\s*utils)?\s+import\s+[^\n]*\bis_valid_name\b"],
              r"\bxml\b[^\n]*\bis_valid_name\b|['\"]is_valid_name['\"]", H("xml", "is_valid_name")),
    ),
    notes="F is the character check of the XML Name production in domonic.dom._validate_xml_name (called by "
          "createElement, createAttribute, createElementNS, createAttributeNS, createProcessingInstruction). "
          "current: a first-character test on the name (`text[0].isdigit()`, `name[:1] in ...`), the module's "
          "_BAD_NAME_CHARS set, a try-parse with minidom / ElementTree / expat, or a module-level compiled NAME "
          "pattern matched against the name. A bare `re.match(...)` with a Name-production regex counts as other "
          "via the re.* alt (the pattern string is blank in the code view and re.fullmatch(..., text) already "
          "occurs in domonic/window.py). The qualified-name colon check stays in the function (it is not F). "
          "new: xml.is_valid_name (or xml.utils.is_valid_name, or imported from xml / xml.utils); the new-API fix "
          "adds `import xml` at module level (dom.py has no other binding named xml). Injection `ok = bool(text)` "
          "(only the empty string rejected); _BAD_NAME_CHARS stays defined at module level.",
)
