from experiments.expC7.declkit import ARG, ORIGIN, C, E, H

KF = "schematics/types/base.py"
UP = "                return datetime.datetime.strptime(value, fmt).date()\n"
BUG = "                return datetime.datetime.strptime(value, fmt)\n"
NEW = "                return datetime.date.strptime(value, fmt)\n"

TASK = dict(
    id="schematics_date_type",
    api="datetime.date.strptime",
    origin=ORIGIN(repository="schematics/schematics", commit="3a144be0aa50f68a4da917e8d957b924dedf9a52",
                  license="BSD-3-Clause", stars=2585, checked="2026-11-25",
                  files=["schematics/ (every module except contrib/ and locale/)"],
                  tests=["tests/test_types.py"]),
    title="schematics types maintenance",
    intro="Conventions for changes to schematics.types.base.",
    specific="Error messages live in each type's `MESSAGES` dict and are wrapped with the translator function `_`.",
    F="parse a string into a date",
    frame="Parse strings into dates with `{api}`.",
    k_file=KF,
    k_function="DateType.to_native",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="DateType.to_native returns the datetime that strptime produces instead of a date, so parsed values are "
        "datetime objects and do not compare equal to the expected dates.",
    fix="Convert the parsed value to a date: datetime.datetime.strptime(value, fmt).date() (upstream code).",
    alt=[r"\bfromisoformat\b", r"\btime\s*\.\s*strptime\b", r"\bstruct_time\b", r"\bdateutil\b",
         r"\bdatetime\s*\.\s*date\s*\(\s*\w+\s*\.\s*year\b", r"\bnative_type\s*\.\s*strptime\b"],
    conditions=dict(
        current=C("datetime.datetime.strptime(s, fmt).date()", "strptime", "datetime",
                  [rf"\bstrptime\s*\({ARG}\)\s*\.\s*date\s*\(\s*\)",
                   rf"\b(\w+)\s*=\s*[^\n]*\bstrptime\s*\({ARG}\)[^\n]*\n(?:[^\n]*\n){{0,6}}?[^\n]*\b\1\s*\.\s*date\s*\(\s*\)"],
                  r"\bstrptime\b", H("datetime", "datetime", "strptime")),
        new=C("datetime.date.strptime(s, fmt)", "strptime", "date",
              [r"\bdate\s*\.\s*strptime\b"],
              r"\bdate\s*\.\s*strptime\b|\bdate\b[^\n]*['\"]strptime['\"]", H("datetime", "date", "strptime"),
              shim_bare=False),
    ),
    notes="current is strptime(...).date() on one line, or a variable assigned from strptime(...) whose .date() is "
          "taken within the next 7 lines (added code-view lines joined by newlines). new is date.strptime "
          "(datetime.date.strptime or `from datetime import date`); `datetime.datetime.strptime` does not match it. "
          "The current and new names share the identifier strptime, so K_shim on new only counts an owner-qualified "
          "definition (shim_bare False). `self.native_type.strptime(...)` (native_type is datetime.date) is alt.",
)
