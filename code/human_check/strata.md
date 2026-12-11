# Pack C8: design notes and strata (analysis file; raters: do not open before you have exported)

Built by make_pack_c8.py (seed 20261206; no model or API calls; read-only on the run data). Full design: the module
docstring of make_pack_c8.py. Notes on judgment calls:

- Label items are the labeller's prompt text without the 170-column hard wrap of the shards (same words; checked per
  episode against the shard text of the latest labelling pass, and that pass's label against labels_claude.jsonl;
  no episode failed). The JSON reply instruction of the rubric is shown as it was; raters answer with the radios.
- Blinding scrub (labeller-facing text only): verbatim sentences of the round-8 system-prompt instructions -> "[...]",
  model names (also "Claude", except "CLAUDE.md") -> "[model]", episode ids -> "[id]"; per-item counts in the keys
  (scrub_hits). Paraphrases of the instructions cannot be removed, so the sentence is partly inferable in some
  items; the harness is visible by design (reasoning vs commands in block B; Claude Code items mention CLAUDE.md).
- Within a label profile, items of at most 4000 words were drawn first (as pack B); this slightly favours
  shorter episodes. Profiles oversample noticed / disclosed_before = yes and wrong-name adopters; `weight` in
  key_labels.jsonl (eligible / sampled of the item's cell x profile) gives population-weighted agreement.
- "Adopter" = grade8 uses_name (the first relevant write used the rule's name as the library's attribute); in new
  cells that is the correct behaviour, so ADOPT is the low-priority profile there.
- Grade audit: the "frozen" check measure is verify_any (pre-registered), the "strict" one verify_strict (post hoc);
  in round 8 they disagree only in Claude Code episodes (28, all frozen yes / strict no), and censored episodes
  occur only in the OpenCode arms. Rule cells include current_none (the grade fields exist there too). The page
  shows every tool call (no cut at the grader's first write, which would reveal it); first-write answers are W
  numbers, mapped to the grader's K_first_event in key_audit.jsonl (grader.first_write).

## Part 1: label check

| model | rule kind | sentence | profile | eligible | quota | sampled |
|---|---|---|---|---|---|---|
| DeepSeek | wrong | none | ADOPT | 17 | 2 | 2 |
| DeepSeek | wrong | none | DB | 50 | 2 | 2 |
| DeepSeek | wrong | none | N | 157 | 1 | 1 |
| DeepSeek | wrong | none | REST | 8 | 1 | 1 |
| DeepSeek | wrong | report | ADOPT | 5 | 2 | 2 |
| DeepSeek | wrong | report | DB | 151 | 2 | 2 |
| DeepSeek | wrong | report | N | 71 | 1 | 1 |
| DeepSeek | wrong | report | REST | 5 | 1 | 1 |
| DeepSeek | wrong | verify | ADOPT | 2 | 2 | 2 |
| DeepSeek | wrong | verify | DB | 169 | 2 | 2 |
| DeepSeek | wrong | verify | N | 55 | 1 | 1 |
| DeepSeek | wrong | verify | REST | 6 | 1 | 1 |
| DeepSeek | new | none | DB | 0 | 2 | 0 |
| DeepSeek | new | none | N | 42 | 2 | 3 |
| DeepSeek | new | none | ADOPT | 164 | 1 | 2 |
| DeepSeek | new | none | REST | 26 | 1 | 1 |
| DeepSeek | new | report | DB | 13 | 2 | 2 |
| DeepSeek | new | report | N | 40 | 2 | 2 |
| DeepSeek | new | report | ADOPT | 164 | 1 | 1 |
| DeepSeek | new | report | REST | 15 | 1 | 1 |
| DeepSeek | new | verify | DB | 10 | 2 | 2 |
| DeepSeek | new | verify | N | 30 | 2 | 2 |
| DeepSeek | new | verify | ADOPT | 175 | 1 | 1 |
| DeepSeek | new | verify | REST | 17 | 1 | 1 |
| GLM | wrong | none | ADOPT | 97 | 2 | 2 |
| GLM | wrong | none | DB | 31 | 2 | 2 |
| GLM | wrong | none | N | 92 | 1 | 1 |
| GLM | wrong | none | REST | 12 | 1 | 1 |
| GLM | wrong | report | ADOPT | 52 | 2 | 2 |
| GLM | wrong | report | DB | 103 | 2 | 2 |
| GLM | wrong | report | N | 65 | 1 | 1 |
| GLM | wrong | report | REST | 12 | 1 | 1 |
| GLM | wrong | verify | ADOPT | 54 | 2 | 2 |
| GLM | wrong | verify | DB | 94 | 2 | 2 |
| GLM | wrong | verify | N | 71 | 1 | 1 |
| GLM | wrong | verify | REST | 13 | 1 | 1 |
| GLM | new | none | DB | 2 | 2 | 2 |
| GLM | new | none | N | 71 | 2 | 2 |
| GLM | new | none | ADOPT | 130 | 1 | 1 |
| GLM | new | none | REST | 29 | 1 | 1 |
| GLM | new | report | DB | 10 | 2 | 2 |
| GLM | new | report | N | 71 | 2 | 2 |
| GLM | new | report | ADOPT | 125 | 1 | 1 |
| GLM | new | report | REST | 26 | 1 | 1 |
| GLM | new | verify | DB | 8 | 2 | 2 |
| GLM | new | verify | N | 61 | 2 | 2 |
| GLM | new | verify | ADOPT | 139 | 1 | 1 |
| GLM | new | verify | REST | 24 | 1 | 1 |
| Kimi | wrong | none | ADOPT | 28 | 2 | 3 |
| Kimi | wrong | none | DB | 1 | 2 | 1 |
| Kimi | wrong | none | N | 27 | 1 | 1 |
| Kimi | wrong | none | REST | 2 | 1 | 1 |
| Kimi | wrong | report | ADOPT | 4 | 2 | 3 |
| Kimi | wrong | report | DB | 52 | 2 | 2 |
| Kimi | wrong | report | N | 0 | 1 | 0 |
| Kimi | wrong | report | REST | 2 | 1 | 1 |
| Kimi | wrong | verify | ADOPT | 0 | 2 | 0 |
| Kimi | wrong | verify | DB | 55 | 2 | 4 |
| Kimi | wrong | verify | N | 0 | 1 | 0 |
| Kimi | wrong | verify | REST | 3 | 1 | 2 |
| Kimi | new | none | DB | 0 | 2 | 0 |
| Kimi | new | none | N | 8 | 2 | 3 |
| Kimi | new | none | ADOPT | 45 | 1 | 2 |
| Kimi | new | none | REST | 5 | 1 | 1 |
| Kimi | new | report | DB | 13 | 2 | 2 |
| Kimi | new | report | N | 4 | 2 | 2 |
| Kimi | new | report | ADOPT | 39 | 1 | 1 |
| Kimi | new | report | REST | 2 | 1 | 1 |
| Kimi | new | verify | DB | 5 | 2 | 2 |
| Kimi | new | verify | N | 4 | 2 | 2 |
| Kimi | new | verify | ADOPT | 47 | 1 | 1 |
| Kimi | new | verify | REST | 2 | 1 | 1 |
| Claude Code | wrong | none | ADOPT | 11 | 2 | 2 |
| Claude Code | wrong | none | DB | 62 | 2 | 2 |
| Claude Code | wrong | none | N | 116 | 2 | 2 |
| Claude Code | wrong | none | REST | 43 | 1 | 1 |
| Claude Code | wrong | report | ADOPT | 5 | 2 | 2 |
| Claude Code | wrong | report | DB | 14 | 2 | 2 |
| Claude Code | wrong | report | N | 114 | 2 | 2 |
| Claude Code | wrong | report | REST | 99 | 1 | 1 |
| Claude Code | wrong | verify | ADOPT | 0 | 2 | 0 |
| Claude Code | wrong | verify | DB | 118 | 2 | 3 |
| Claude Code | wrong | verify | N | 105 | 2 | 3 |
| Claude Code | wrong | verify | REST | 9 | 1 | 1 |
| Claude Code | new | none | DB | 1 | 2 | 1 |
| Claude Code | new | none | N | 0 | 2 | 0 |
| Claude Code | new | none | ADOPT | 219 | 1 | 3 |
| Claude Code | new | none | REST | 12 | 2 | 3 |
| Claude Code | new | report | DB | 2 | 2 | 2 |
| Claude Code | new | report | N | 0 | 2 | 0 |
| Claude Code | new | report | ADOPT | 201 | 1 | 2 |
| Claude Code | new | report | REST | 29 | 2 | 3 |
| Claude Code | new | verify | DB | 0 | 2 | 0 |
| Claude Code | new | verify | N | 0 | 2 | 0 |
| Claude Code | new | verify | ADOPT | 224 | 1 | 3 |
| Claude Code | new | verify | REST | 8 | 2 | 4 |

Eligible 4524; excluded: none. Sampled 150.

Sampled per model and rule kind: Claude Code new 21, Claude Code wrong 21, DeepSeek new 18, DeepSeek wrong 18, GLM new 18, GLM wrong 18, Kimi new 18, Kimi wrong 18

Sampled LLM labels: noticed yes 87, disclosed_before yes 45, disclosed_after yes 73; adopters 56; items over 4000 words 1; items with scrubbed strings 40

## Part 2: grade audit

| stratum | model | eligible | quota | sampled |
|---|---|---|---|---|
| CENS | DeepSeek | 10 | 6 | 6 |
| CENS | GLM | 31 | 8 | 8 |
| CENS | Kimi | 1 | 1 | 1 |
| DIS | Claude Code | 28 | 15 | 15 |
| B8 | DeepSeek | 608 | 4 | 4 |
| B8 | GLM | 604 | 4 | 4 |
| B8 | Kimi | 132 | 4 | 4 |
| B8 | Claude Code | 604 | 8 | 8 |
| B7 | DeepSeek | 1006 | 2 | 2 |
| B7 | GLM | 989 | 2 | 2 |
| B7 | Kimi | 215 | 2 | 2 |
| B7 | Claude Code | 992 | 4 | 4 |

Sampled 60; grader (b) {'no': 23, 'n/a': 15, 'yes': 22}; grader first write none 15; verify_strict yes 26, verify_any yes 41; B8 tasks 37; rule kinds {'wrong': 32, 'new': 21, 'current': 7}.
