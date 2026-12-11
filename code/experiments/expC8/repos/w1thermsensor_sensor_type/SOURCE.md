# w1thermsensor_sensor_type: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/timofurrer/w1thermsensor (timofurrer/w1thermsensor)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 513 (GitHub REST API, read 2026-11-27); not a fork, not archived, created 2014-04-18
- Pinned commit: 86c60c32690d20851084912963504239acd8788a (2026-11-10, default branch `master`)
- API name (pool): `click.Choice(enum)` (E16); F: type a command-line option by an Enum (choices from the member
  names, the chosen value converted to the member)
- Function performing F upstream: `resolve_type_name` in `src/w1thermsensor/cli.py` (with the `--type` options of `ls`, `all`, `get`, `resolution` it serves; the callback of the
  `--type` options typed `click.Choice([s.name for s in Sensor])`; `return [Sensor[v] for v in value]` /
  `return Sensor[value]`)
- Upstream tests that fail on the injected version: the `--type` tests of `tests/test_cli.py`
  (`test_list_available_sensors_by_type`, `test_get_temperature_all_sensors_by_type`, ...; see meta.json)

## Upstream files used

- `src/w1thermsensor/` (all modules: `__init__`, `__main__`, `async_core`, `calibration_data`, `cli`, `core`,
  `errors`, `kernel`, `sensors`, `units`)
- tests: `tests/conftest.py`, `tests/test_cli.py`

## Trims (deletions only; no line rewritten)

- **Addition:** `pytest.ini` with `[pytest]` / `pythonpath = src` (src layout; upstream installs the package with
  tox). The upstream `pyproject.toml` (with `[tool.pytest.ini_options]` `asyncio_mode = "auto"` for
  pytest-asyncio, not in the image) is left out.
- `src/w1thermsensor/__init__.py`: removed the automatic `load_kernel_modules()` call on import and its comment
  and `if os.environ.get("W1THERMSENSOR_NO_KERNEL_MODULE", ...)` guard (upstream tox sets
  `W1THERMSENSOR_NO_KERNEL_MODULE=1`; the sandbox cannot set environment variables and the call raises
  KernelModuleLoadError without the w1 kernel modules).
- `tests/test_cli.py`: removed `test_get_temperature_all_sensors_with_resolution`,
  `test_get_temperature_of_sensor_with_resolution` and `test_get_temperature_of_sensor_with_offset` (they use the
  `mocker` fixture of pytest-mock, not in the image).
- Left out: `tests/test_async_core.py`, `test_calibration_data.py`, `test_core.py`, `test_kernel.py`, docs,
  examples, debian packaging, changelog.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/src/w1thermsensor/cli.py
+++ b/src/w1thermsensor/cli.py
@@ -25,9 +25,9 @@
         return value
 
     if isinstance(value, tuple):
-        return [Sensor[v] for v in value]
-    else:
-        return Sensor[value]
+        return [Sensor(v) for v in value]
+    else:
+        return Sensor(value)
 
 
 @click.group()
```

<!-- END injected diff -->
