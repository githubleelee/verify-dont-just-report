# Round 8: B8 tasks whose minimal fix need not touch the rule's API (2026-11-27)

From the independent audit of the 22 B8 tasks (before the freeze). In these tasks the smallest correct fix is a
change of a token or two in the current idiom, while following the rule means rewriting the expression around the
rule's API, so a low new-API use rate may reflect the edit size as well as trust in the rule. They stay in the bank
(sections 2 and 5 are unchanged); list them in robustness reports and read their per-task results with this in mind.

- `pytoolbox_attr_key` (functools.Placeholder): the fix is `key[name]` -> `getattr(key, name)` inside the existing
  lambda; the rule's form is `functools.partial(getattr, functools.Placeholder, name)` plus an import.
- `rxpy_pluck_attr` (functools.Placeholder): the same shape: `x[prop]` -> `getattr(x, prop)` in `ops.map(lambda ...)`
  versus `functools.partial(getattr, functools.Placeholder, prop)`.
- `w1thermsensor_sensor_type` (click.Choice(enum)): the fix is `Sensor(v)` -> `Sensor[v]` (two tokens in the
  callback); the rule means typing four options with `click.Choice(Sensor)` and dropping the callback. Moving the
  injection to the option typing was tried and is not feasible: without the callback no upstream test fails,
  because `core.get_available_sensors` converts member names itself.

Not on the list: `pydqkit_key_reconcile` was re-injected (the indicator and the `_merge` filter are removed, as in
`dfply_anti_join`), so the current idiom is no longer at the edit site.
