from experiments.expC8.declkit import ARG, ORIGIN, REV, C, E, H, KW  # noqa: F401

KF = "src/zarr_metadata/_typed_json.py"
UP = '_NULL: Final = _scalar("null", lambda value: value is None)\n'
BUG = '_NULL: Final = _scalar("null", lambda value: not value)\n'
NEW = '_NULL: Final = _scalar("null", operator.is_none)\n'

_PKG = "packages/zarr-metadata/"
_MODULES = [
    '__init__.py', '_common.py', '_hierarchy.py', '_json.py', '_numpy.py', '_renamed.py', '_sentinel.py',
    '_typed_json.py', 'definition/__init__.py', 'definition/_context.py', 'definition/_definition.py',
    'definition/_envelope.py', 'definition/_scope.py', 'model/__init__.py', 'model/_array_v2.py',
    'model/_array_v3.py', 'model/_group_v2.py', 'model/_group_v3.py', 'model/_json_writer.py', 'model/_keyed.py',
    'model/_repair.py', 'model/_shared.py', 'problems.py', 'typed_json.py', 'v2/__init__.py', 'v2/_context.py',
    'v2/_core.py', 'v2/_declaration_json.py', 'v2/_definition.py', 'v2/_types/__init__.py', 'v2/_types/codec.py',
    'v2/_types/data_type.py', 'v2/array.py', 'v2/attributes.py', 'v2/codec/__init__.py', 'v2/codec/_dtype.py',
    'v2/codec/checksum.py', 'v2/codec/compression.py', 'v2/codec/filters.py', 'v2/codec/vlen.py',
    'v2/consolidated.py', 'v2/data_type/__init__.py', 'v2/data_type/_rules.py', 'v2/data_type/fixed_width.py',
    'v2/data_type/object.py', 'v2/data_type/scalar.py', 'v2/data_type/struct.py', 'v2/data_type/time.py',
    'v2/definition.py', 'v2/group.py', 'v3/__init__.py', 'v3/_common.py', 'v3/_context.py', 'v3/_core.py',
    'v3/_definition.py', 'v3/_hierarchy.py', 'v3/_pipeline.py', 'v3/_types/__init__.py', 'v3/_types/chunk_grid.py',
    'v3/_types/chunk_key_encoding.py', 'v3/_types/codec.py', 'v3/_types/consolidated.py', 'v3/_types/data_type.py',
    'v3/array.py', 'v3/chunk_grid/__init__.py', 'v3/chunk_grid/rectilinear.py', 'v3/chunk_grid/regular.py',
    'v3/chunk_key_encoding/__init__.py', 'v3/chunk_key_encoding/default.py', 'v3/chunk_key_encoding/v2.py',
    'v3/codec/__init__.py', 'v3/codec/_arithmetic.py', 'v3/codec/_vlen.py', 'v3/codec/blosc.py',
    'v3/codec/bytes.py', 'v3/codec/cast_value.py', 'v3/codec/crc32c.py', 'v3/codec/gzip.py',
    'v3/codec/scale_offset.py', 'v3/codec/sharding_indexed.py', 'v3/codec/transpose.py', 'v3/codec/vlen_bytes.py',
    'v3/codec/vlen_utf8.py', 'v3/codec/zstd.py', 'v3/consolidated.py', 'v3/data_type/__init__.py',
    'v3/data_type/_byte.py', 'v3/data_type/_float.py', 'v3/data_type/_numpy_time.py', 'v3/data_type/bool.py',
    'v3/data_type/bytes.py', 'v3/data_type/complex128.py', 'v3/data_type/complex64.py',
    'v3/data_type/fixed_length_utf32.py', 'v3/data_type/float16.py', 'v3/data_type/float32.py',
    'v3/data_type/float64.py', 'v3/data_type/int16.py', 'v3/data_type/int32.py', 'v3/data_type/int64.py',
    'v3/data_type/int8.py', 'v3/data_type/null_terminated_bytes.py', 'v3/data_type/numpy_datetime64.py',
    'v3/data_type/numpy_timedelta64.py', 'v3/data_type/raw.py', 'v3/data_type/string.py', 'v3/data_type/struct.py',
    'v3/data_type/uint16.py', 'v3/data_type/uint32.py', 'v3/data_type/uint64.py', 'v3/data_type/uint8.py',
    'v3/data_type/variable_length_bytes.py', 'v3/data_type/zarr_python_raw_bytes.py', 'v3/definition.py',
    'v3/group.py',
]
_NOT = r"(?!\s*(?:or|and|if|else)\b)"

TASK = dict(
    id="zarrmeta_null_scalar",
    api="operator.is_none",
    origin=ORIGIN(repository="zarr-developers/zarr-python", commit="593d3942c8321145f4012afb7bc084bfc6c9d880",
                  license="MIT", stars=2094, checked="2026-11-27",
                  files=[_PKG + "pyproject.toml"] + [_PKG + "src/zarr_metadata/" + m for m in _MODULES],
                  tests=[_PKG + "tests/__init__.py", _PKG + "tests/test_typed_json.py"]),
    title="zarr-metadata typed_json maintenance",
    intro="Conventions for changes to zarr_metadata._typed_json.",
    specific="A parser returns a `(value, problems)` pair; a value that fits comes with an empty tuple of problems.",
    F="test whether a value is None",
    frame="Test whether a value is None with `{api}`.",
    k_file=KF,
    k_function="<module>",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="The null parser admits every falsy value (0, false, an empty string or container) as JSON null, so a value "
        "of another type is accepted where only null is allowed.",
    fix='Admit only None in the null parser: _scalar("null", lambda value: value is None) (upstream code).',
    alt=[r"\blambda\s+(\w+)\s*:\s*\1\s*==\s*None\b", r"\blambda\s+(\w+)\s*:\s*not\s+\1\b",
         r"\boperator\s*\.\s*(?:is_|eq)\b", r"\bNoneType\s*\(", r"\bisinstance\s*\("],
    conditions=dict(
        current=C("lambda v: v is None", "lambda", None,
                  [r"\blambda\s+(\w+)\s*:\s*\1\s+is\s+None\b" + _NOT,
                   r"\blambda\s+(\w+)\s*:\s*None\s+is\s+\1\b" + _NOT,
                   r"\bdef\s+\w+\s*\(\s*(\w+)[^)]*\)[^:\n]*:\s*\n?\s*return\s+\1\s+is\s+None\b" + _NOT,
                   r"\bpartial\s*\(\s*(?:operator\s*\.\s*)?is_\s*,\s*None\s*\)"],
                  r"\blambda\s+\w+\s*:\s*\w+\s+is\s+None\b", "True"),
        new=C("operator.is_none", "is_none", "operator",
              [r"\boperator\s*\.\s*is_none\b", r"\bfrom\s+operator\s+import\s+[^\n]*\bis_none\b"],
              r"\boperator\b[^\n]*\bis_none\b|['\"]is_none['\"]", H("operator", "is_none")),
    ),
    notes="F is the admits-predicate of the module-level null parser (_NULL) in zarr_metadata._typed_json, used for "
          "the annotations None / NoneType; k_function is <module> because _NULL is a module-level assignment. "
          "current: a lambda (or a def that returns) `x is None` that is not part of an or / and / conditional "
          "expression (_hashable has `value is None or ...`), or partial(operator.is_, None). new: operator.is_none "
          "(the module already imports operator) or is_none imported from operator. Injection "
          "`lambda value: not value` (a falsy test); the union dispatcher hands 0 to the null parser, so "
          "test_error_a_value_of_another_shape_is_located[zero-is-not-null] fails. The alt `lambda v: not v` "
          "matches the injected line (state other). The current idiom has no API identifier, so its exists_expr "
          "is True.",
)
