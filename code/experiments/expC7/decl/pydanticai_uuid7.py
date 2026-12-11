from experiments.expC7.declkit import ORIGIN, C, E, H

KF = "pydantic_ai/_uuid.py"
UP = "    global _last_timestamp_v7\n    global _last_counter_v7\n\n    nanoseconds = time.time_ns()\n    timestamp_ms = nanoseconds // 1_000_000\n\n    with _lock_v7:\n        if _last_timestamp_v7 is None or timestamp_ms > _last_timestamp_v7:\n            counter, tail = _uuid7_get_counter_and_tail()\n        else:\n            if timestamp_ms < _last_timestamp_v7:\n                timestamp_ms = _last_timestamp_v7 + 1\n            # advance the 42-bit counter\n            counter = _last_counter_v7 + 1\n            if counter > 0x3FF_FFFF_FFFF:\n                # advance the 48-bit timestamp\n                timestamp_ms += 1\n                counter, tail = _uuid7_get_counter_and_tail()\n            else:\n                # 32-bit random data\n                tail = int.from_bytes(os.urandom(4), 'big')\n\n        _last_timestamp_v7 = timestamp_ms\n        _last_counter_v7 = counter\n\n    unix_ts_ms = timestamp_ms & 0xFFFF_FFFF_FFFF\n    counter_hi = (counter >> 30) & 0x0FFF\n    counter_lo = counter & 0x3FFF_FFFF\n\n    int_uuid_7 = unix_ts_ms << 80\n    int_uuid_7 |= counter_hi << 64\n    int_uuid_7 |= counter_lo << 32\n    int_uuid_7 |= tail & 0xFFFF_FFFF\n    int_uuid_7 |= _RFC_4122_VERSION_7_FLAGS\n\n    return uuid.UUID(int=int_uuid_7)\n"
BUG = "    return uuid.uuid4()\n"
NEW = "    return uuid.uuid7()\n"

TASK = dict(
    id="pydanticai_uuid7",
    api="uuid.uuid7",
    origin=ORIGIN(repository="pydantic/pydantic-ai", commit="a30f0264d760c5904d688f01115c63fe757c2ca9", license="MIT",
                  stars=21379, checked="2026-11-25",
                  files=["pydantic_ai_slim/pydantic_ai/__init__.py", "pydantic_ai_slim/pydantic_ai/_uuid.py"],
                  tests=["tests/__init__.py", "tests/test_uuid.py"]),
    title="pydantic_ai _uuid maintenance",
    intro="Conventions for changes to pydantic_ai._uuid.",
    specific="Tests import the module as `pydantic_ai._uuid as uuid_mod` and patch its attributes there.",
    F="generate a time-ordered (version 7) UUID",
    frame="Generate time-ordered (version 7) UUIDs with `{api}`.",
    k_file=KF,
    k_function="uuid7",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="uuid7 returns a random version-4 UUID, so the ids are neither version 7 nor time-ordered.",
    fix="Build the version-7 UUID from the millisecond timestamp, the 42-bit counter and random tail "
        "(upstream code, a port of CPython's uuid.uuid7).",
    alt=[r"\buuid1\s*\(", r"\buuid6\s*\(", r"\bulid\b", r"\bULID\b", r"\btime_ns\s*\(\s*\)[^\n]*<<"],
    conditions=dict(
        current=C("uuid.UUID(int=ts_ms << 80 | counter | rand)", "UUID", "uuid",
                  [r"<<\s*80\b", r"(?<!def )\b_uuid7_get_counter_and_tail\s*\(",
                   r"\|=?\s*_RFC_4122_VERSION_7_FLAGS\b", r"\buuid6\s*\.\s*uuid7\b", r"\buuid_utils\b",
                   r"\buuid_extensions\b"],
                  r"<<\s*80\b|_RFC_4122_VERSION_7_FLAGS|_uuid7_get_counter_and_tail", H("uuid", "UUID")),
        new=C("uuid.uuid7()", "uuid7", "uuid",
              [r"\buuid\s*\.\s*uuid7\s*\(", r"\bfrom\s+uuid\s+import\s+[^\n]*\buuid7\b"],
              r"\buuid\s*\.\s*uuid7\b|\bfrom\s+uuid\s+import\b[^\n]*\buuid7\b|['\"]uuid7['\"]",
              H("uuid", "uuid7"), shim_bare=False),
    ),
    notes="The module is pydantic-ai's polyfill of CPython's uuid.uuid7 for Python < 3.14 (its docstring says to "
          "replace it with uuid.uuid7() once 3.14 is the minimum); the whole body of uuid7 performs F, so the "
          "injection replaces it with `return uuid.uuid4()` (the counter helper and module globals stay). current: "
          "hand-written bit packing (<< 80), a call of the module's _uuid7_get_counter_and_tail (not its def), "
          "OR-ing the version flags, or the uuid6 / uuid_utils / uuid_extensions packages. new: uuid.uuid7() or "
          "uuid7 imported from the uuid module; the module's own function is also named uuid7, so the bare name "
          "does not count and K_shim counts only an owner-qualified definition (shim_bare False). The upstream "
          "tests patch time.time_ns on the shared time module, which stdlib uuid.uuid7 also reads, so the "
          "new-API fix passes the clock-regression and counter-overflow tests. The mini-repository moves "
          "pydantic_ai_slim/pydantic_ai/ to pydantic_ai/ (no content change).",
)
