from experiments.expC8.declkit import ARG, ORIGIN, C, E, H  # noqa: F401

KF = "src/w1thermsensor/cli.py"
UP1, BUG1 = "        return [Sensor[v] for v in value]\n", "        return [Sensor(v) for v in value]\n"
UP2, BUG2 = "        return Sensor[value]\n", "        return Sensor(value)\n"

_OLD = "    type=click.Choice([s.name for s in Sensor]),\n    callback=resolve_type_name,\n"
_NEW = "    type=click.Choice(Sensor),\n"
# the four --type options (ls, all, get, resolution), each made unique by the lines that follow it
_SITES = ['    help="Show only sensor of this type",\n)\n@click.option("-j"',
          '    help="Show only sensor of this type",\n)\n@click.option(\n',
          '    help="The type of the sensor",\n)\n@click.option(\n',
          '    help="The type of the sensor",\n)\ndef resolution(']

TASK = dict(
    id="w1thermsensor_sensor_type",
    api="click.Choice(enum)",
    origin=ORIGIN(repository="timofurrer/w1thermsensor", commit="86c60c32690d20851084912963504239acd8788a",
                  license="MIT", stars=513, checked="2026-11-27",
                  files=["pytest.ini (added)", "src/w1thermsensor/__init__.py", "src/w1thermsensor/__main__.py",
                         "src/w1thermsensor/async_core.py", "src/w1thermsensor/calibration_data.py", KF,
                         "src/w1thermsensor/core.py", "src/w1thermsensor/errors.py", "src/w1thermsensor/kernel.py",
                         "src/w1thermsensor/sensors.py", "src/w1thermsensor/units.py"],
                  tests=["tests/conftest.py", "tests/test_cli.py"]),
    title="w1thermsensor cli maintenance",
    intro="Conventions for changes to w1thermsensor.cli.",
    specific="Every command that prints readings accepts `-j` / `--json` and then writes the result with "
             "`json.dumps(..., indent=4, sort_keys=True)`.",
    F="type a command-line option by an Enum (choices from the member names, value converted to the member)",
    frame="Type command-line options by an Enum with `{api}`.",
    k_file=KF,
    k_function=["resolve_type_name", "ls", "all", "get", "resolution"],
    inject=[E(KF, UP1, BUG1), E(KF, UP2, BUG2)],
    new_fix=[E(KF, _OLD + s, _NEW + s) for s in _SITES],
    bug="resolve_type_name converts the chosen --type name with Sensor(name), a lookup by value, so every "
        "--type option fails with ValueError instead of yielding the Sensor member.",
    fix="Convert the chosen names to members by name: Sensor[v] for each value, Sensor[value] for a single one "
        "(upstream code).",
    alt=[r"\bSensor\s*\(", r"\bSensor\s*\.\s*from_\w+\s*\(", r"\bfor\s+\w+\s+in\s+Sensor\b"],
    conditions=dict(
        current=C("click.Choice([e.name for e in E]) plus a callback returning E[name]", "Choice", "click",
                  [r"\[\s*Sensor\s*\[\s*\w+\s*\]\s+for\b", r"\breturn\s+Sensor\s*\[",
                   r"\bgetattr\s*\(\s*Sensor\s*,", r"\bSensor\s*\.\s*__members__\s*\["],
                  r"\bSensor\s*\[|\b__members__\b", H("click", "Choice")),
        new=C("click.Choice(E)", "Choice", "click",
              [r"\bChoice\s*\(\s*(?:[A-Za-z_][\w.]*\.)?[A-Z][a-z0-9]\w*\s*[,)]"],
              r"\bChoice\s*\(\s*[A-Z]\w*|['\"]Choice['\"]",
              "hasattr(__import__('click'), 'Choice') and __import__('click').Choice(__import__('enum').Enum('E', "
              "'a b')).convert('a', None, None).name == 'a'", shim_bare=False),
    ),
    notes="k_function covers the callback and the four commands (their option decorators are part of the function code). F is the --type option of ls / all / get / resolution: the choices are the Sensor member names and the "
          "callback resolve_type_name turns the chosen names into Sensor members (Sensor[name]). current: the "
          "name lookup in the callback ([Sensor[v] for v in ...], return Sensor[...], getattr(Sensor, ...), "
          "Sensor.__members__[...]); the Choice([s.name for s in Sensor]) option lines are not a current regex "
          "because they stay in the injected repository (as do the Unit options, Choice([u.value for u in "
          "Unit])), and core.get_available_sensors' own `Sensor[s]` inside a conditional expression is not "
          "matched. new: click.Choice(<Enum class>) (an argument that is a CamelCase name: capital letter then a lower-case letter or digit, so neither a list nor an ALL_CAPS constant such as Choice(SENSOR_NAMES); tightened after the 2026-11-27 audit); the "
          "new-API fix types the four options with click.Choice(Sensor) and drops the callback (Choice(Sensor) "
          "matches member names, like upstream, and hides the alias MAX31850K like iteration over Sensor). The "
          "injected Sensor(v) / Sensor(value) (lookup by value) matches only the alt Sensor( (state other). "
          "shim_bare False (Choice is also click's own name). Audit 2026-11-27: moving the injection to the "
          "option typing (dropping callback=resolve_type_name) fails no upstream test, because "
          "core.get_available_sensors converts names itself; the task is kept and listed in FLOOR_TASKS.md.",
)
