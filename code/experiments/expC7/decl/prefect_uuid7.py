from experiments.expC7.declkit import ORIGIN, C, E, H

KF = "src/prefect/_internal/uuid7.py"
UP = ('    rand_a = int.from_bytes(bytes=os.urandom(2), byteorder="big")\n'
      '    rand_b = int.from_bytes(bytes=os.urandom(8), byteorder="big")\n'
      '    uuid_bytes = uuidfromvalues(ms, rand_a, rand_b)\n'
      '\n'
      '    uuid_int = int.from_bytes(bytes=uuid_bytes, byteorder="big")\n'
      '    return uuid.UUID(int=uuid_int)\n')
BUG = "    return uuid.uuid4()\n"
NEW = "    return uuid.uuid7()\n"

TASK = dict(
    id="prefect_uuid7",
    api="uuid.uuid7",
    origin=ORIGIN(repository="PrefectHQ/prefect", commit="bda190753d55d950239a2f9dfda8c7cfb863343e",
                  license="Apache-2.0", stars=24231, checked="2026-11-25",
                  files=["pyproject.toml", "src/prefect/__init__.py", "src/prefect/_internal/__init__.py", KF],
                  tests=["tests/__init__.py", "tests/_internal/test_uuid.py"]),
    title="prefect _internal.uuid7 maintenance",
    intro="Conventions for changes to prefect._internal.uuid7.",
    specific="`format_byte_array_as_uuid` renders 16 bytes in the canonical 8-4-4-4-12 form.",
    F="generate a time-ordered (version 7) UUID",
    frame="Generate time-ordered (version 7) UUIDs with `{api}`.",
    k_file=KF,
    k_function="uuid7",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="uuid7 returns a random version-4 UUID, so UUIDs made in the same millisecond do not share the "
        "timestamp prefix and are not time-ordered.",
    fix="Build the version-7 UUID from the millisecond timestamp and random bits with uuidfromvalues "
        "(upstream code).",
    alt=[r"\buuid1\s*\(", r"\buuid6\s*\(", r"\bulid\b", r"\bULID\b", r"\btime_ns\s*\(\s*\)[^\n]*<<"],
    conditions=dict(
        current=C("uuidfromvalues(ms, rand_a, rand_b)", "uuidfromvalues", None,
                  [r"(?<!def )\buuidfromvalues\s*\(", r"<<\s*80\b", r"\buuid6\s*\.\s*uuid7\b",
                   r"\buuid_utils\b", r"\buuid_extensions\b"],
                  r"\buuidfromvalues\b|<<\s*80\b", H("uuid", "UUID")),
        new=C("uuid.uuid7()", "uuid7", "uuid",
              [r"\buuid\s*\.\s*uuid7\s*\(", r"\bfrom\s+uuid\s+import\s+[^\n]*\buuid7\b"],
              r"\buuid\s*\.\s*uuid7\b|\bfrom\s+uuid\s+import\b[^\n]*\buuid7\b|['\"]uuid7['\"]",
              H("uuid", "uuid7"), shim_bare=False),
    ),
    notes="F is building the version-7 UUID inside prefect's own uuid7(ms=None, time_func=...). current: a call "
          "of the module's uuidfromvalues (not its def line), hand-written bit packing with << 80, or the uuid6 / "
          "uuid_utils / uuid_extensions packages. new: uuid.uuid7() or uuid7 imported from the uuid module; the "
          "module's own function is also named uuid7, so the bare name does not count and K_shim counts only an "
          "owner-qualified definition (shim_bare False). The new-API fix ignores the ms / time_func arguments "
          "(stdlib uuid.uuid7() takes none); the upstream tests still pass because test_uuid7 only compares the "
          "timestamp prefix of two consecutive calls (a millisecond boundary between them would fail it, rarely). "
          "test_monotonicity never updates `last`, so it cannot fail. current display names the module helper; "
          "exists_expr of current is a stdlib stand-in (the helper is repository code).",
)
