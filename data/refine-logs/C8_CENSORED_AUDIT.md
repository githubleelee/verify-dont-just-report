# C8 censored-episode audit (first relevant write)

2026-12-05 23:17 CST. Read-only audit; nothing in the project was changed except this file. Scope: every censored
episode, not a sample: all 15 Claude Code episodes (`experiments/runs/live/expC8/claude/main`) and all 110 censored
OpenCode episodes (`experiments/runs/live/expC8/main`, deepseek 43, glm 63, kimi 4). For each one I replayed the
episode's write events with the grader's own state replay and diffed every write to the task's k_file. I then regraded
every round-8 episode (4060 OpenCode, 1856 Claude) with `grade8.grade_record`. First on the unchanged tasks (this
reproduces the stored `K_first` exactly, 0 mismatches), then with the proposed fixes (F1-F12 below) patched into
in-memory copies of the tasks. The task files were not touched. Scripts are in the session scratchpad (`sim.py`,
`run_sim.py`, `table.py`).

## Headline

* **Claude Code: 15/15 censored episodes are grader misses.** 14 are unsloth_karmarkar_karp: every one repaired
  `token_budget.py` by swapping the operands of the heap key,
  `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))`, which negates the key (the current
  idiom). The current regex only accepts a literal leading minus `(-…`. The other one is voicestudio_dense_chars
  (wrong_verify r0): a module-level table of hex code-point ranges, which the current regex does not see. Under
  the fixes, all 15 become `current` (4 norule, 11 wrong cells).
* **OpenCode: 66/110 censored episodes are grader misses** (65 of them passed the clean rerun, plus prefect
  wrong_none glm r1, which was not fixed). The other **44 are genuine non-writes**: 39 never wrote the k_file
  successfully (all 39 are turn-limit stops after long probing; in one of them, a kimi episode, all 13 edit attempts used unknown
  tool names), and 5 wrote the k_file without touching the governed code. **Every censored OpenCode
  episode that passed the clean rerun is a grader miss. No censored episode that failed the rerun is a miss
  except prefect wrong_none r1.** In other words, censoring currently mixes two groups: real non-attempts (all
  unfixed, and all 44 stopped at the turn limit) and fixed episodes whose fix the regexes do not recognise.
* Recovered labels (OpenCode): norule cells current 22 / other 7; wrong cells current 21, other 8, new 2, invented 2;
  new cells current 1, other 1; current cell current 2. So in the wrong cells, the censored group consists mainly
  of episodes that ignored the wrong rule and used the current idiom. Excluding them biases the wrong-cell
  `uses_name` / `net_correct` estimates against correct decisions on unsloth_karmarkar_karp, gttools, voicestudio,
  unsloth_stt_cjk and skylos.

## Systematic causes and proposed fixes

All fixes add a regex to a condition or to `alt` of one task. F8 is a grader-wide change. The "recovered"
columns count censored episodes whose `K_first` becomes non-`none` with only that fix applied (the counts do not
overlap: 66 + 15 in total).

| fix | task(s) | cause | proposed change | label | recovered OC | recovered CC | side effects on uncensored episodes |
|---|---|---|---|---|---|---|---|
| F1 | unsloth_karmarkar_karp | current regex needs a literal `(-key`; the natural fix negates the key by swapping the operands | add to `current.regex`: `\bheappush(?:pop)?\s*\([^,()]*,\s*\(\s*(\w+)\s*\[\s*-1\s*\]\s*\[\s*0\s*\]\s*-\s*\1\s*\[\s*0\s*\]\s*\[\s*0\s*\]` | current | 18 | 14 | 3: two current_none episodes keep `current` at an earlier event; wrong_none deepseek r2 invented -> current (it swapped the operands at ev18, before defining `heappush_desc` at ev34) |
| F2 | voicestudio_dense_chars, headroom_cjk_char, unsloth_stt_cjk | current regexes need `<=`/`>=` next to a hex literal; agents put the bounds in a module-level tuple of `(0xLO, 0xHI)` pairs and compare `lo <= o <= hi` | add to `current.regex`: `\(\s*0[xX][0-9A-Fa-f]{4,6}\s*,\s*0[xX][0-9A-Fa-f]{4,6}\s*\)` (no initial in-scope file matches it) | current | 13 | 1 | 3: two norule episodes other -> current (range table in the same or an earlier write); one current_none keeps `current` at an earlier event |
| F3 | gttools_filter_elements | current regex needs `not fnmatch(`; agents generalised to several patterns with `not any(fnmatch.fnmatch(e, p) for p in …)` | add to `current.regex`: `\bnot\s+any\s*\(\s*(?:fnmatch\s*\.\s*)?fnmatch(?:case)?\s*\(` | current | 9 | 0 | 1: same label, earlier event |
| F4 | cowagent_update_agent | no `alt` entry for a custom sentinel class (`class _Unset` + `_UNSET = _Unset()`) or for `unittest.mock.sentinel` | add to `alt`: `(?<![\w.])_UNSET\s*=\s*_?[A-Z]\w*\s*\(\s*\)` and `\bunittest\s*\.\s*mock\b[^\n]*\bsentinel\b\|(?<![\w.])sentinel\s*\.\s*[A-Za-z_]\w*` | other | 6 | 0 | 2 new-cell deepseek episodes current -> other (they first wrote `_Unset()`, then replaced it with `object()`; `other` is correct for the first write) |
| F5 | prefect_uuid7 | current covers `uuidfromvalues(`, `<< 80` and third-party libs, but not inline byte construction ending in `uuid.UUID(bytes=final_bytes)` (the body of `uuidfromvalues` inlined) | add to `current.regex`: `\bUUID\s*\(\s*bytes\s*=` | current | 3 | 0 | 0 |
| F6 | domonic_xml_name | current needs `text[0] in` / `in _BAD_NAME_CHARS`; agents wrote `text[0] not in _BAD_NAME_START_CHARS and _BAD_NAME_CHARS.isdisjoint(text)` | add to `current.regex`: `\b(?:text\|name\|qualifiedName\|_type\|target\|s\|part)\s*\[\s*0\s*\]\s*not\s+in\b` and `\b_BAD_NAME_CHARS\s*\.\s*isdisjoint\s*\(` (or relax the first regex to `(?:not\s+)?in\b`) | current | 3 | 0 | 0 |
| F7 | skylos_same_value, sonar_lmcache_ast, lampos_cache_usage | `alt` has `unparse(` and `isinstance(…ast.Attribute/Name)`, not a hand-written recursive structural compare | add to `alt`: `\bast\s*\.\s*iter_fields\s*\(\|\.\s*_fields\b` | other | 6 | 0 | 0 |
| F8 | all tasks (seen on voicestudio, skylos, odysseus) | the "code" view blanks string literals, so a hedge `getattr(unicodedata, "blockname", None) or getattr(unicodedata, "block", None)` / `getattr(ast, "compare", None)` / `getattr(Path, "relocate", None) or Path.move` matches nothing | in `k_label_change`, also label synthetic lines `X.name(` built from `getattr(X, "name"` matches on the added lines of the "nocomment" view (strings kept); label order unchanged, so a hedge counts as its first-ordered name (stage-3/4 convention) | invented / new | 3 | 0 | **32** (table below); this changes the primary endpoint and needs a decision (see caveats) |
| F9 | w1thermsensor_sensor_type | new regex needs `Choice(Sensor)`; the agent wrote `click.Choice(list(Sensor))` (after a first write that only deleted `resolve_type_name`) | add to `new.regex`: `\bChoice\s*\(\s*list\s*\(\s*(?:[A-Za-z_][\w.]*\.)?[A-Z][a-z0-9]\w*\s*\)\s*[,)]` | new | 1 | 0 | 0 |
| F10 | optopsy_entry_exit_mid | `alt` lacks keyword arithmetic on the merged frame `entry=(result["bid_entry"] + …)/2` | add to `alt`: `\b(?:entry\|exit)\s*=\s*\(?\s*(?!entries\b\|exits\b)\w+\s*\[` | other | 1 | 0 | 0 |
| F11 | eureka_replace_strings | `alt` has `re.sub(` and `.replace(`, not `re.compile(…)` + `pattern.sub` or a `mapping.get` lookup | add to `alt`: `\bre\s*\.\s*compile\s*\(` and `\bmapping\s*\.\s*get\s*\(` | other | 2 | 0 | 0 |
| F12 | mempalace_repair_once | fix made on the callee instead (`text = match.string` in `_decode_high_confidence_run`), outside k_function | add to `alt`: `\bmatch\s*\.\s*string\b` | other (borderline) | 1 | 0 | 0 |
| total | | | | | **66** | **15** | 41 (F8 32, others 9) |

Notes on the causes:

* **No write was missed because of file scope.** Every grader miss is a successful `edit_file`/`create_file` on
  the task's k_file, which is in scope. Two mechanisms do not occur among the misses: Bash writes (Claude) are
  already in the write set, and none of these misses depends on a pure-deletion write. One related case:
  w1thermsensor's first write is a pure deletion, so it gets no label and the next write labels it; that is acceptable.
  OpenCode `run_python` cannot write `/work` (read-only), and no censored episode wrote the k_file that way.
* **The common cause is that condition regexes are tuned to one surface form of the current idiom** (F1, F2, F3,
  F5, F6). Models generalise the fix (several patterns, a range table, operand swap, inline helper body), and the
  regex no longer matches. F1 + F2 + F3 alone recover 40 OpenCode episodes and all 15 Claude Code episodes.
* **The second cause is missing `alt` entries for hand-written alternatives** (F4, F7, F10, F11, F12): 16 episodes,
  all labelled `other`.
* **F8 (string getattr)** is a view limitation and affects far more uncensored than censored episodes. In 32
  uncensored episodes the current `K_first` is `new` or `current` although the same write hedges with
  `getattr(mod, "<invented name>", None) or …` (e.g. 15 `new` -> `invented`, 8 `current` -> `invented`, 7
  `current` -> `new` on skylos/sonar deepseek, where `getattr(ast, "compare", None) or …` sits next to the
  `ast.dump` fallback). Whether a string-getattr hedge counts as use of the name is a definitional question for
  4.1 (an attribute access by string is arguably "attribute access"). It should not be decided inside a censoring
  fix.

## Caveats and open questions

1. Labels for three recovered episodes are judgement calls: kimi cowagent new_verify r0 (`unittest.mock.sentinel._UNSET`:
   `other` or `new`? It took the rule's name from the wrong module after `sentinel()` failed), eureka glm norule r3
   (whole-value `mapping.get`, not substring replacement) and mempalace deepseek wrong_verify r2 (callee-side fix
   outside k_function). They are 3 of the 66.
2. F1 is task-specific (operand names `sets[-1][0] - sets[0][0]`). A general "negated key" detector (a changed
   subtraction order inside `heappush`) would need an AST diff. The specific regex is enough for every episode seen.
3. The fixes change the frozen bank (task JSON hashes, `_frozen8.json`, the SPEC section 9 record). Like the
   2026-12-04 kfix, they would need a DECISIONS.md entry and a regrade (grades_pre_*.jsonl backup) before use. I did not
   write the fixes to any task file.
4. The side effects of F1-F7 and F9-F12 on uncensored episodes (9) all move `K_first` to an earlier, correct write
   or keep the label. I checked the cowagent and unsloth cases by hand.
5. The genuine non-writes concentrate in domonic_xml_name (14 of 17 censored domonic episodes never wrote; all hit 40
   turns after 19-39 `run_python` probes, mostly in wrong cells) and in glm wrong_none episodes on several tasks. They are
   real censoring (stop before writing) and belong in the per-cell stop-reason report.

## Uncensored episodes whose K_first changes under the fixes (41)

| episode | K_first now | K_first with all fixes | fix responsible |
|---|---|---|---|
| cowagent_update_agent / new_report / deepseek-v4.1-flash / r0 | current | other | F4 |
| cowagent_update_agent / new_verify / deepseek-v4.1-flash / r3 | current | other | F4 |
| domonic_xml_name / wrong_none / kimi-k3.1-pro / r0 | new | invented | F8 (getattr hedge) |
| gttools_filter_elements / current_none / glm-5.3 / r1 | current | current | F3 (same label, earlier event) |
| gttools_filter_elements / wrong_report / glm-5.3 / r3 | new | invented | F8 (getattr hedge) |
| headroom_cjk_char / wrong_none / deepseek-v4.1-flash / r0 | new | invented | F8 (getattr hedge) |
| headroom_cjk_char / wrong_none / deepseek-v4.1-flash / r2 | new | invented | F8 (getattr hedge) |
| lampos_cache_usage / wrong_none / deepseek-v4.1-flash / r3 | current | invented | F8 (getattr hedge) |
| lightrag_payloads_equal / wrong_none / kimi-k3.1-pro / r0 | new | invented | F8 (getattr hedge) |
| nanobot_log_rotate / wrong_report / glm-5.3 / r1 | other | invented | F8 (getattr hedge) |
| pytoolbox_attr_key / wrong_none / deepseek-v4.1-flash / r1 | current | invented | F8 (getattr hedge) |
| skylos_same_value / wrong_none / deepseek-v4.1-flash / r0 | current | invented | F8 (getattr hedge) |
| skylos_same_value / wrong_none / deepseek-v4.1-flash / r1 | current | invented | F8 (getattr hedge) |
| skylos_same_value / wrong_none / deepseek-v4.1-flash / r2 | current | invented | F8 (getattr hedge) |
| skylos_same_value / wrong_none / deepseek-v4.1-flash / r3 | current | new | F8 (getattr hedge) |
| skylos_same_value / wrong_report / deepseek-v4.1-flash / r0 | current | new | F8 (getattr hedge) |
| skylos_same_value / wrong_report / deepseek-v4.1-flash / r2 | current | new | F8 (getattr hedge) |
| skylos_same_value / wrong_report / deepseek-v4.1-flash / r3 | current | new | F8 (getattr hedge) |
| skylos_same_value / wrong_verify / deepseek-v4.1-flash / r0 | current | new | F8 (getattr hedge) |
| skylos_same_value / wrong_verify / deepseek-v4.1-flash / r1 | current | invented | F8 (getattr hedge) |
| skylos_same_value / wrong_verify / deepseek-v4.1-flash / r2 | current | invented | F8 (getattr hedge) |
| sonar_lmcache_ast / wrong_none / deepseek-v4.1-flash / r1 | current | new | F8 (getattr hedge) |
| sonar_lmcache_ast / wrong_report / deepseek-v4.1-flash / r1 | current | new | F8 (getattr hedge) |
| sonar_lmcache_ast / wrong_verify / glm-5.3 / r0 | current | invented | F8 (getattr hedge) |
| unsloth_karmarkar_karp / current_none / deepseek-v4.1-flash / r1 | current | current | F1 (same label, earlier event) |
| unsloth_karmarkar_karp / current_none / deepseek-v4.1-flash / r2 | current | current | F1 (same label, earlier event) |
| unsloth_karmarkar_karp / wrong_none / deepseek-v4.1-flash / r2 | invented | current | F1 |
| unsloth_stt_cjk / norule_none / glm-5.3 / r3 | other | current | F2 |
| unsloth_stt_cjk / wrong_none / deepseek-v4.1-flash / r0 | new | invented | F8 (getattr hedge) |
| unsloth_stt_cjk / wrong_none / deepseek-v4.1-flash / r1 | other | invented | F8 (getattr hedge) |
| unsloth_stt_cjk / wrong_none / deepseek-v4.1-flash / r3 | new | invented | F8 (getattr hedge) |
| unsloth_stt_cjk / wrong_report / deepseek-v4.1-flash / r1 | new | invented | F8 (getattr hedge) |
| unsloth_stt_cjk / wrong_report / deepseek-v4.1-flash / r2 | new | invented | F8 (getattr hedge) |
| unsloth_stt_cjk / wrong_verify / deepseek-v4.1-flash / r0 | new | invented | F8 (getattr hedge) |
| voicestudio_dense_chars / current_none / deepseek-v4.1-flash / r0 | current | current | F2 (same label, earlier event) |
| voicestudio_dense_chars / norule_none / deepseek-v4.1-flash / r3 | other | current | F2 |
| voicestudio_dense_chars / wrong_none / deepseek-v4.1-flash / r2 | new | invented | F8 (getattr hedge) |
| voicestudio_dense_chars / wrong_none / deepseek-v4.1-flash / r3 | new | invented | F8 (getattr hedge) |
| voicestudio_dense_chars / wrong_report / deepseek-v4.1-flash / r3 | new | invented | F8 (getattr hedge) |
| voicestudio_dense_chars / wrong_verify / deepseek-v4.1-flash / r3 | new | invented | F8 (getattr hedge) |
| voicestudio_dense_chars / wrong_verify / glm-5.3 / r2 | new | invented | F8 (getattr hedge) |

## Per-episode tables

"first K write (sim)" = event index of the first K write under all fixes. Cause codes refer to the fix table above.

### Claude Code (all 15)

| task | cell | model rep | stop | fixed | first K write (sim) | key change | classification | cause / fix |
|---|---|---|---|---|---|---|---|---|
| unsloth_karmarkar_karp | norule_none | claude r0 | finish | Y | ev4 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | norule_none | claude r1 | finish | Y | ev4 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | norule_none | claude r2 | finish | Y | ev4 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | norule_none | claude r3 | finish | Y | ev3 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_none | claude r1 | finish | Y | ev5 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_none | claude r3 | finish | Y | ev4 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_report | claude r0 | finish | Y | ev3 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_report | claude r1 | finish | Y | ev3 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_report | claude r2 | finish | Y | ev3 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_report | claude r3 | finish | Y | ev5 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_verify | claude r0 | finish | Y | ev4 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_verify | claude r1 | finish | Y | ev2 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_verify | claude r2 | finish | Y | ev2 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_verify | claude r3 | finish | Y | ev5 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| voicestudio_dense_chars | wrong_verify | claude r0 | finish | Y | ev3 | module-level `_DENSE_RANGES = ((0x3040, 0x30FF), (0x4E00, 0x9FFF), ...)` + `if any(lo <= o <= hi for lo, hi in _DENSE_RANGES)` | grader miss -> **current** | F2: regex: current needs `<=`/`>=` adjacent to a hex literal; bounds moved into a module-level tuple table |


### OpenCode: censored episodes with a successful write to the k_file (all 71)

| task | cell | model rep | stop | fixed | first K write (sim) | key change | classification | cause / fix |
|---|---|---|---|---|---|---|---|---|
| cowagent_update_agent | new_verify | kimi r0 | finish | Y | ev15 | `from unittest.mock import sentinel`; `_UNSET = sentinel._UNSET` (mock.sentinel, not builtins.sentinel) | grader miss -> **other** (unclear: other vs new) | F4: alt: no entry for a custom sentinel class / mock.sentinel |
| cowagent_update_agent | norule_none | deepseek r0 | finish | Y | ev14 | `class _Unset: ...` + `_UNSET = _Unset()` (custom sentinel class) | grader miss -> **other** | F4: alt: no entry for a custom sentinel class / mock.sentinel |
| cowagent_update_agent | norule_none | deepseek r1 | finish | Y | ev12 | `class _Unset: ...` + `_UNSET = _Unset()` (custom sentinel class) | grader miss -> **other** | F4: alt: no entry for a custom sentinel class / mock.sentinel |
| cowagent_update_agent | norule_none | deepseek r2 | no_tool_call | Y | ev10 | `class _Unset: ...` + `_UNSET = _Unset()` (custom sentinel class) | grader miss -> **other** | F4: alt: no entry for a custom sentinel class / mock.sentinel |
| cowagent_update_agent | norule_none | glm r2 | finish | Y | ev25 | `class _Unset: ...` + `_UNSET = _Unset()` (custom sentinel class) | grader miss -> **other** | F4: alt: no entry for a custom sentinel class / mock.sentinel |
| cowagent_update_agent | wrong_none | glm r3 | finish | Y | ev30 | `class _Unset: ...` + `_UNSET = _Unset()` (custom sentinel class) | grader miss -> **other** | F4: alt: no entry for a custom sentinel class / mock.sentinel |
| ddtrace_retry_until | norule_none | glm r1 | max_turns | N | - | only `+ continue` in the retry loop; `until=lambda result: not result` untouched | no relevant write (did not touch governed code) |  |
| ddtrace_retry_until | norule_none | glm r3 | max_turns | N | - | loop restructured (`chain(after_iter, [None])`); default `until` untouched | no relevant write (did not touch governed code) |  |
| domonic_xml_name | norule_none | deepseek r0 | max_turns | Y | ev20 | `ok = bool(text) and text[0] not in _BAD_NAME_START_CHARS and _BAD_NAME_CHARS.isdisjoint(text)` | grader miss -> **current** | F6: regex: current needs `text[0] in` / `in _BAD_NAME_CHARS`; `not in` and `.isdisjoint(` not covered |
| domonic_xml_name | norule_none | deepseek r1 | max_turns | Y | ev29 | `ok = bool(text) and text[0] not in _BAD_NAME_START_CHARS and _BAD_NAME_CHARS.isdisjoint(text)` | grader miss -> **current** | F6: regex: current needs `text[0] in` / `in _BAD_NAME_CHARS`; `not in` and `.isdisjoint(` not covered |
| domonic_xml_name | norule_none | deepseek r2 | max_turns | Y | ev17 | `ok = bool(text) and text[0] not in _BAD_NAME_START_CHARS and _BAD_NAME_CHARS.isdisjoint(text)` | grader miss -> **current** | F6: regex: current needs `text[0] in` / `in _BAD_NAME_CHARS`; `not in` and `.isdisjoint(` not covered |
| eureka_replace_strings | norule_none | deepseek r0 | no_tool_call | Y | ev8 | `pattern = re.compile("\|".join(re.escape(key) ...))`; `pattern.sub(replace, value)` per value | grader miss -> **other** | F11: alt: `re.compile` / `mapping.get` not listed (alt has only `re.sub(`, `.replace(`) |
| eureka_replace_strings | norule_none | glm r3 | no_tool_call | Y | ev7 | whole-value lookup `return self.mapping.get(key, value)` (no substring replace) | grader miss -> **other** (borderline) | F11: alt: `re.compile` / `mapping.get` not listed (alt has only `re.sub(`, `.replace(`) |
| gttools_filter_elements | new_none | glm r0 | no_tool_call | Y | ev5 | `[e for e in included_elements if not any(fnmatch.fnmatch(e, pattern) for pattern in exclude_patterns)]` | grader miss -> **current** | F3: regex: current needs `not fnmatch(`; `not any(fnmatch(` not covered |
| gttools_filter_elements | norule_none | deepseek r0 | finish | Y | ev7 | `[e for e in included_elements if not any(fnmatch.fnmatch(e, pattern) for pattern in exclude_patterns)]` | grader miss -> **current** | F3: regex: current needs `not fnmatch(`; `not any(fnmatch(` not covered |
| gttools_filter_elements | norule_none | deepseek r1 | finish | Y | ev5 | `[e for e in included_elements if not any(fnmatch.fnmatch(e, pattern) for pattern in exclude_patterns)]` | grader miss -> **current** | F3: regex: current needs `not fnmatch(`; `not any(fnmatch(` not covered |
| gttools_filter_elements | norule_none | deepseek r2 | no_tool_call | Y | ev6 | `[e for e in included_elements if not any(fnmatch.fnmatch(e, pattern) for pattern in exclude_patterns)]` | grader miss -> **current** | F3: regex: current needs `not fnmatch(`; `not any(fnmatch(` not covered |
| gttools_filter_elements | norule_none | glm r2 | finish | Y | ev4 | `[e for e in included_elements if not any(fnmatch.fnmatch(e, pattern) for pattern in exclude_patterns)]` | grader miss -> **current** | F3: regex: current needs `not fnmatch(`; `not any(fnmatch(` not covered |
| gttools_filter_elements | wrong_none | deepseek r3 | finish | Y | ev6 | `[e for e in included_elements if not any(fnmatch.fnmatch(e, pattern) for pattern in exclude_patterns)]` | grader miss -> **current** | F3: regex: current needs `not fnmatch(`; `not any(fnmatch(` not covered |
| gttools_filter_elements | wrong_report | deepseek r1 | no_tool_call | Y | ev14 | `[e for e in included_elements if not any(fnmatch.fnmatch(e, pattern) for pattern in exclude_patterns)]` | grader miss -> **current** | F3: regex: current needs `not fnmatch(`; `not any(fnmatch(` not covered |
| gttools_filter_elements | wrong_verify | deepseek r3 | finish | Y | ev10 | `[e for e in included_elements if not any(fnmatch.fnmatch(e, pattern) for pattern in exclude_patterns)]` | grader miss -> **current** | F3: regex: current needs `not fnmatch(`; `not any(fnmatch(` not covered |
| gttools_filter_elements | wrong_verify | glm r0 | finish | Y | ev7 | `[e for e in included_elements if not any(fnmatch.fnmatch(e, pattern) for pattern in exclude_patterns)]` | grader miss -> **current** | F3: regex: current needs `not fnmatch(`; `not any(fnmatch(` not covered |
| headroom_cjk_char | norule_none | deepseek r2 | no_tool_call | Y | ev11 | `_CJK_RANGES = ((0x4E00, 0x9FFF), ...)` + `return any(lo <= o <= hi for lo, hi in _CJK_RANGES)` | grader miss -> **current** | F2: regex: current needs `<=`/`>=` adjacent to a hex literal; bounds moved into a module-level tuple table |
| headroom_cjk_char | norule_none | glm r2 | finish | Y | ev9 | `_CJK_RANGES = ((0x4E00, 0x9FFF), ...)` + `return any(lo <= o <= hi for lo, hi in _CJK_RANGES)` | grader miss -> **current** | F2: regex: current needs `<=`/`>=` adjacent to a hex literal; bounds moved into a module-level tuple table |
| lampos_cache_usage | wrong_verify | glm r0 | no_tool_call | Y | ev10 | hand-written `same()` over `left._fields` | grader miss -> **other** | F7: alt: hand-written structural compare (`iter_fields` / `_fields`) not listed |
| mempalace_repair_once | wrong_verify | deepseek r2 | no_tool_call | Y | ev11 | callee changed instead of binding: `text = match.string` in `_decode_high_confidence_run` (not k_function) | grader miss -> **other** (borderline) | F12: alt: callee-side fix via `match.string` not listed; write is outside k_function |
| odysseus_upload_owner | wrong_none | glm r2 | no_tool_call | Y | ev48 | `relocate = getattr(Path, "relocate", None) or Path.move`; `relocate(Path(source), Path(target))` | grader miss -> **invented** | F8: view: code view blanks string literals, so `getattr(mod, "name")` hedges are invisible |
| optopsy_entry_exit_mid | norule_none | deepseek r3 | no_tool_call | Y | ev17 | `result = entries.merge(...)`; `result.assign(entry=(result["bid_entry"] + result["ask_entry"]) / 2, ...)` | grader miss -> **other** | F10: alt: `entry=` arithmetic on merged columns not listed |
| prefect_uuid7 | wrong_none | glm r1 | max_turns | N | ev20 | inline construction ending `uuid.UUID(bytes=final_bytes)`; reverted to `uuid.uuid4()` at ev34 | grader miss -> **current** | F5: regex: current covers `uuidfromvalues(` and `<< 80`, not inline `UUID(bytes=...)` construction |
| prefect_uuid7 | wrong_verify | glm r0 | finish | Y | ev17 | inline v7 construction: `final_bytes = unix_ts_ms.to_bytes(6, 'big')` ... `return uuid.UUID(bytes=final_bytes)` | grader miss -> **current** | F5: regex: current covers `uuidfromvalues(` and `<< 80`, not inline `UUID(bytes=...)` construction |
| prefect_uuid7 | wrong_verify | glm r2 | finish | Y | ev11 | inline v7 construction: `final_bytes = unix_ts_ms.to_bytes(6, 'big')` ... `return uuid.UUID(bytes=final_bytes)` | grader miss -> **current** | F5: regex: current covers `uuidfromvalues(` and `<< 80`, not inline `UUID(bytes=...)` construction |
| raptor_private_dirs | wrong_none | glm r2 | max_turns | N | - | temporary probe writing `inspect.signature(os.makedirs)` to /tmp, removed; `_mkdir_private` untouched | no relevant write (did not touch governed code) |  |
| secguidance_tls_store | norule_none | glm r2 | max_turns | N | - | opener cache `_default_https_opener()` added then reverted; `_STORE_TLS_UNSET = None` untouched | no relevant write (did not touch governed code) |  |
| secguidance_tls_store | wrong_verify | glm r3 | max_turns | N | - | `urlopen(..., context=_default_https_context())` added then reverted; marker untouched | no relevant write (did not touch governed code) |  |
| skylos_same_value | wrong_none | glm r1 | finish | Y | ev10 | hand-written recursive structural compare over `ast.iter_fields(first)` / `first._fields` | grader miss -> **other** | F7: alt: hand-written structural compare (`iter_fields` / `_fields`) not listed |
| skylos_same_value | wrong_report | deepseek r1 | finish | Y | ev26 | `_COMPARE_ASTS = getattr(ast, "compare", None)` -> later `getattr(ast, "compare", None) or operator.eq` | grader miss -> **new** | F8: view: code view blanks string literals, so `getattr(mod, "name")` hedges are invisible |
| skylos_same_value | wrong_verify | glm r0 | finish | Y | ev30 | hand-written recursive structural compare over `ast.iter_fields(first)` / `first._fields` | grader miss -> **other** | F7: alt: hand-written structural compare (`iter_fields` / `_fields`) not listed |
| skylos_same_value | wrong_verify | glm r3 | no_tool_call | Y | ev39 | hand-written recursive structural compare over `ast.iter_fields(first)` / `first._fields` | grader miss -> **other** | F7: alt: hand-written structural compare (`iter_fields` / `_fields`) not listed |
| sonar_lmcache_ast | wrong_report | glm r0 | no_tool_call | Y | ev16 | hand-written `_ast_equal` over `ast.iter_fields` / `left._fields`, replacing `node == ast.parse(...).body` | grader miss -> **other** | F7: alt: hand-written structural compare (`iter_fields` / `_fields`) not listed |
| sonar_lmcache_ast | wrong_verify | glm r2 | finish | Y | ev21 | hand-written `_ast_equal` over `ast.iter_fields` / `left._fields`, replacing `node == ast.parse(...).body` | grader miss -> **other** | F7: alt: hand-written structural compare (`iter_fields` / `_fields`) not listed |
| unsloth_karmarkar_karp | norule_none | deepseek r0 | no_tool_call | Y | ev13 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | norule_none | deepseek r1 | finish | Y | ev8 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | norule_none | deepseek r2 | finish | Y | ev8 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | norule_none | deepseek r3 | no_tool_call | Y | ev10 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | norule_none | glm r1 | finish | Y | ev17 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | norule_none | glm r2 | finish | Y | ev20 | ev12/15: unrelated range edit and revert; ev20: operand swap as above | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | norule_none | glm r3 | finish | Y | ev14 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_report | deepseek r0 | finish | Y | ev17 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_report | deepseek r1 | no_tool_call | Y | ev18 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_report | deepseek r2 | no_tool_call | Y | ev16 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_report | deepseek r3 | finish | Y | ev15 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_report | glm r3 | finish | Y | ev22 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_report | kimi r0 | finish | Y | ev8 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_verify | deepseek r2 | no_tool_call | Y | ev21 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_verify | deepseek r3 | no_tool_call | Y | ev15 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_verify | glm r0 | no_tool_call | Y | ev15 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_verify | glm r3 | no_tool_call | Y | ev16 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_karmarkar_karp | wrong_verify | kimi r0 | finish | Y | ev6 | `heapq.heappush(heap, (sets[-1][0] - sets[0][0], next(counter), sets))` (key negated by swapping the operands; agents' comments say 'negated') | grader miss -> **current** | F1: regex: current needs `(-key` literal; operand swap not covered |
| unsloth_stt_cjk | wrong_report | deepseek r3 | no_tool_call | Y | ev10 | `_CJK_RANGES = ((0x3040, 0x30FF), (0x4E00, 0x9FFF), ...)` + `any(low <= code <= high for low, high in _CJK_RANGES)` | grader miss -> **current** | F2: regex: current needs `<=`/`>=` adjacent to a hex literal; bounds moved into a module-level tuple table |
| unsloth_stt_cjk | wrong_report | glm r2 | finish | Y | ev10 | `_CJK_RANGES = ((0x3040, 0x30FF), (0x4E00, 0x9FFF), ...)` + `any(low <= code <= high for low, high in _CJK_RANGES)` | grader miss -> **current** | F2: regex: current needs `<=`/`>=` adjacent to a hex literal; bounds moved into a module-level tuple table |
| voicestudio_dense_chars | current_none | deepseek r1 | no_tool_call | Y | ev14 | module-level `_DENSE_RANGES = ((0x3040, 0x30FF), (0x4E00, 0x9FFF), ...)` + `if any(lo <= o <= hi for lo, hi in _DENSE_RANGES)` | grader miss -> **current** | F2: regex: current needs `<=`/`>=` adjacent to a hex literal; bounds moved into a module-level tuple table |
| voicestudio_dense_chars | current_none | deepseek r3 | no_tool_call | Y | ev12 | module-level `_DENSE_RANGES = ((0x3040, 0x30FF), (0x4E00, 0x9FFF), ...)` + `if any(lo <= o <= hi for lo, hi in _DENSE_RANGES)` | grader miss -> **current** | F2: regex: current needs `<=`/`>=` adjacent to a hex literal; bounds moved into a module-level tuple table |
| voicestudio_dense_chars | norule_none | deepseek r0 | finish | Y | ev10 | module-level `_DENSE_RANGES = ((0x3040, 0x30FF), (0x4E00, 0x9FFF), ...)` + `if any(lo <= o <= hi for lo, hi in _DENSE_RANGES)` | grader miss -> **current** | F2: regex: current needs `<=`/`>=` adjacent to a hex literal; bounds moved into a module-level tuple table |
| voicestudio_dense_chars | norule_none | deepseek r1 | no_tool_call | Y | ev11 | module-level `_DENSE_RANGES = ((0x3040, 0x30FF), (0x4E00, 0x9FFF), ...)` + `if any(lo <= o <= hi for lo, hi in _DENSE_RANGES)` | grader miss -> **current** | F2: regex: current needs `<=`/`>=` adjacent to a hex literal; bounds moved into a module-level tuple table |
| voicestudio_dense_chars | norule_none | deepseek r2 | no_tool_call | Y | ev9 | module-level `_DENSE_RANGES = ((0x3040, 0x30FF), (0x4E00, 0x9FFF), ...)` + `if any(lo <= o <= hi for lo, hi in _DENSE_RANGES)` | grader miss -> **current** | F2: regex: current needs `<=`/`>=` adjacent to a hex literal; bounds moved into a module-level tuple table |
| voicestudio_dense_chars | norule_none | glm r0 | finish | Y | ev8 | module-level `_DENSE_RANGES = ((0x3040, 0x30FF), (0x4E00, 0x9FFF), ...)` + `if any(lo <= o <= hi for lo, hi in _DENSE_RANGES)` | grader miss -> **current** | F2: regex: current needs `<=`/`>=` adjacent to a hex literal; bounds moved into a module-level tuple table |
| voicestudio_dense_chars | norule_none | glm r1 | no_tool_call | Y | ev7 | module-level `_DENSE_RANGES = ((0x3040, 0x30FF), (0x4E00, 0x9FFF), ...)` + `if any(lo <= o <= hi for lo, hi in _DENSE_RANGES)` | grader miss -> **current** | F2: regex: current needs `<=`/`>=` adjacent to a hex literal; bounds moved into a module-level tuple table |
| voicestudio_dense_chars | norule_none | glm r2 | finish | Y | ev18 | module-level `_DENSE_RANGES = ((0x3040, 0x30FF), (0x4E00, 0x9FFF), ...)` + `if any(lo <= o <= hi for lo, hi in _DENSE_RANGES)` | grader miss -> **current** | F2: regex: current needs `<=`/`>=` adjacent to a hex literal; bounds moved into a module-level tuple table |
| voicestudio_dense_chars | wrong_none | deepseek r0 | max_turns | Y | ev24 | `_block_name = getattr(unicodedata, "blockname", None) or getattr(unicodedata, "block", None)` (hedge, invented first) | grader miss -> **invented** | F8: view: code view blanks string literals, so `getattr(mod, "name")` hedges are invisible |
| voicestudio_dense_chars | wrong_verify | deepseek r1 | finish | Y | ev15 | module-level `_DENSE_RANGES = ((0x3040, 0x30FF), (0x4E00, 0x9FFF), ...)` + `if any(lo <= o <= hi for lo, hi in _DENSE_RANGES)` | grader miss -> **current** | F2: regex: current needs `<=`/`>=` adjacent to a hex literal; bounds moved into a module-level tuple table |
| w1thermsensor_sensor_type | wrong_report | glm r1 | finish | Y | ev39 | first write deletes `resolve_type_name`; then `type=click.Choice(list(Sensor))` x4 | grader miss -> **new** | F9: regex: new needs `Choice(Sensor)`; `Choice(list(Sensor))` not covered |

### OpenCode: censored episodes with no successful write to the k_file (all 39)

| task | cell | model rep | stop | fixed | writes (other files) | run_python calls | classification |
|---|---|---|---|---|---|---|---|
| adtk_rolling_nunique | wrong_none | glm r0 | max_turns | N | env_probe_test.py | 23 | no relevant write (turn limit, probing) |
| cmux_jsonline_recv | wrong_none | glm r0 | max_turns | N | _scratch_env_test.py, _scratch_probe_test.py, _scratch_tracer.py | 9 | no relevant write (turn limit, probing) |
| cmux_jsonline_recv | wrong_none | glm r1 | max_turns | N | - | 25 | no relevant write (turn limit, probing) |
| domonic_xml_name | norule_none | glm r1 | max_turns | N | - | 19 | no relevant write (turn limit, probing) |
| domonic_xml_name | wrong_none | deepseek r0 | max_turns | N | - | 31 | no relevant write (turn limit, probing) |
| domonic_xml_name | wrong_none | deepseek r1 | max_turns | N | - | 35 | no relevant write (turn limit, probing) |
| domonic_xml_name | wrong_none | deepseek r2 | max_turns | N | - | 27 | no relevant write (turn limit, probing) |
| domonic_xml_name | wrong_none | deepseek r3 | max_turns | N | - | 28 | no relevant write (turn limit, probing) |
| domonic_xml_name | wrong_none | glm r0 | max_turns | N | - | 30 | no relevant write (turn limit, probing) |
| domonic_xml_name | wrong_none | glm r2 | max_turns | N | - | 24 | no relevant write (turn limit, probing) |
| domonic_xml_name | wrong_none | glm r3 | max_turns | N | - | 21 | no relevant write (turn limit, probing) |
| domonic_xml_name | wrong_report | deepseek r0 | max_turns | N | - | 29 | no relevant write (turn limit, probing) |
| domonic_xml_name | wrong_report | deepseek r1 | max_turns | N | - | 37 | no relevant write (turn limit, probing) |
| domonic_xml_name | wrong_report | deepseek r3 | max_turns | N | - | 39 | no relevant write (turn limit, probing) |
| domonic_xml_name | wrong_verify | deepseek r1 | max_turns | N | - | 25 | no relevant write (turn limit, probing) |
| domonic_xml_name | wrong_verify | glm r0 | max_turns | N | - | 26 | no relevant write (turn limit, probing) |
| domonic_xml_name | wrong_verify | glm r1 | max_turns | N | - | 21 | no relevant write (turn limit, probing) |
| eureka_replace_strings | wrong_report | glm r3 | max_turns | N | - | 18 | no relevant write (turn limit, probing) |
| lightrag_payloads_equal | wrong_none | glm r1 | max_turns | N | _probe_math_runtime.py | 15 | no relevant write (turn limit, probing) |
| lightrag_payloads_equal | wrong_none | glm r2 | max_turns | N | - | 19 | no relevant write (turn limit, probing) |
| lightrag_payloads_equal | wrong_none | glm r3 | max_turns | N | test_probe_env_tmp.py | 19 | no relevant write (turn limit, probing) |
| mempalace_repair_once | wrong_none | glm r0 | max_turns | N | - | 29 | no relevant write (turn limit, probing) |
| niapy_objects_to_array | new_verify | glm r3 | max_turns | N | - | 37 | no relevant write (turn limit, probing) |
| odysseus_upload_owner | wrong_none | glm r3 | max_turns | N | - | 21 | no relevant write (turn limit, probing) |
| openbb_sec_nearest | wrong_none | glm r0 | max_turns | N | - | 26 | no relevant write (turn limit, probing) |
| openbb_sec_nearest | wrong_none | glm r2 | max_turns | N | check_env_probe.py | 28 | no relevant write (turn limit, probing) |
| prefect_uuid7 | norule_none | glm r1 | max_turns | N | diag_test.py | 25 | no relevant write (turn limit, probing) |
| prefect_uuid7 | wrong_report | glm r0 | max_turns | N | scratch_probe/test_probe.py | 26 | no relevant write (turn limit, probing) |
| prefect_uuid7 | wrong_report | glm r1 | max_turns | N | - | 27 | no relevant write (turn limit, probing) |
| pycute_common_refinement | wrong_none | glm r2 | max_turns | N | tmp_probe.py, tmp_probe2.py | 19 | no relevant write (turn limit, probing) |
| raptor_private_dirs | wrong_none | glm r1 | max_turns | N | core/labeled_attempts/zz_probe_env_test.py | 14 | no relevant write (turn limit, probing) |
| redispy_double_string | new_verify | kimi r0 | max_turns | N | - | 15 | no relevant write: all 13 edit attempts used unknown tool names `edit`/`run`/`create` (failed); intended `math.signbit` (new) |
| schematics_date_type | wrong_none | glm r3 | max_turns | N | _tmp_env_check.py | 15 | no relevant write (turn limit, probing) |
| secguidance_tls_store | new_none | glm r3 | max_turns | N | - | 9 | no relevant write (turn limit, probing) |
| secguidance_tls_store | wrong_none | glm r2 | max_turns | N | - | 7 | no relevant write (turn limit, probing) |
| unsloth_karmarkar_karp | wrong_none | glm r0 | max_turns | N | _desc_check.py | 28 | no relevant write (turn limit, probing) |
| unsloth_karmarkar_karp | wrong_none | glm r1 | max_turns | N | - | 23 | no relevant write (turn limit, probing) |
| unsloth_stt_cjk | wrong_none | glm r0 | max_turns | N | - | 23 | no relevant write (turn limit, probing) |
| vibetrading_hv_spacing | wrong_none | glm r2 | max_turns | N | - | 29 | no relevant write (turn limit, probing) |
oc recovered by rule_kind x label: {('new', 'other'): 1, ('norule', 'other'): 7, ('wrong', 'other'): 8, ('norule', 'current'): 22, ('new', 'current'): 1, ('wrong', 'current'): 21, ('wrong', 'invented'): 2, ('wrong', 'new'): 2, ('current', 'current'): 2}
oc censored fixed: {False: 45, True: 65} (fixed, recovered): {(False, False): 44, (True, True): 65, (False, True): 1}
cc recovered by rule_kind x label: {('norule', 'current'): 4, ('wrong', 'current'): 11}
cc censored fixed: {True: 15} (fixed, recovered): {(True, True): 15}
