# Source: marshmallow_a45329d

- Upstream: https://github.com/marshmallow-code/marshmallow (marshmallow-code/marshmallow)
- Fix commit: a45329dfde2f46bcea67b384912b21ca39fcfbd6; parent: a45329dfde2f46bcea67b384912b21ca39fcfbd6~1; commit date: 2025-12-03
- License: MIT (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): src/marshmallow/validate.py, src/marshmallow/exceptions.py, tests/test_validate.py; the test file is taken at the fix commit, which adds the regression test(s)
- Trimmed / stubbed:
  - src/marshmallow/validate.py moved to marshmallow/validate.py; kept the module docstring, Validator, URL (including the RegexMemoizer and its large regex) and Email byte-identical; dropped And, Range, Length, Equal, Regexp, Predicate, NoneOf, OneOf, ContainsOnly and ContainsNoneOf
  - marshmallow/validate.py: removed the imports zip_longest and attrgetter and the 'if typing.TYPE_CHECKING: from marshmallow import types' block; annotations that mention types.StrSequenceOrSet are left as in upstream and are never evaluated (from __future__ import annotations)
  - src/marshmallow/exceptions.py moved to marshmallow/exceptions.py; kept the module docstring, SCHEMA, MarshmallowError and ValidationError byte-identical; dropped RegistryError, StringNotCollectionError and _FieldInstanceResolutionError
  - Rewrote marshmallow/__init__.py to export only ValidationError (upstream __init__ imports the whole library); 'from marshmallow import ValidationError, validate' in the tests is unchanged
  - tests/test_validate.py: upstream file at the fix commit cut after test_email_repr; the URL tests (including test_url_custom_scheme_case_insensitive) and the Email tests are byte-identical; the tests for the dropped validators and test_and (which needs Range) were removed
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Normalise the schemes in __init__: self.schemes = {s.lower() for s in schemes} if schemes else self.default_schemes. solution.patch is code-line only.
