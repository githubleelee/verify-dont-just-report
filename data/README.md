# Data

`data/` mirrors the original project layout, so that paths in the code, the specifications and the paper apply
unchanged (`experiments/runs/live/...`, `refine-logs/...`), and the Zenodo archives unpack into it.

| path | content |
|---|---|
| `experiments/runs/live/expC8_summary.json`, `expC8_tables.md` | round-8 analysis of DeepSeek, GLM and Kimi (`analyze8`); `_claude_main` for Claude Code (`analyze_claude8`); `_kimi` (`analyze_kimi8`, early descriptive look of 30 November, before the grader fixes: its numbers differ from the paper's; use `expC8_tables.md`) |
| `experiments/runs/live/expC8_*_pre_kfix`, `_pre_r2fix`, `_pre_auditfix`, `_pre_reorder` | the same before each documented fix (SPEC_EXPC8 section 9) |
| `experiments/runs/live/expC8_pooled.*`, `expC8_disclosure.md`, `expC8_probe_tables.md`, `expC8_readj_new*.md` | pooled verify - report, disclosure timing, knowledge probe, noticed re-adjudication |
| `experiments/runs/live/expC8/main/` | `grades.jsonl` (one row per episode attempt; DeepSeek, GLM, Kimi), `labels_claude.jsonl` (noticed / disclosed labels), `labels_readj_new.jsonl` (re-adjudicated noticed, new-rule cells), `auditfix_changed_items.json` |
| `experiments/runs/live/expC8/claude/main/` | the same for Claude Code, plus `labelling_items.jsonl` (the excerpts its labellers saw) and the labels before the excerpt cutoff and the converter fix |
| `experiments/runs/live/expC8/probe/`, `expC8/claude/probe/` | knowledge-probe answers and their classification |
| `experiments/runs/live/expC*_summary*.json`, `expC*_tables*.md` | analysis outputs of rounds 1-7 |
| `experiments/runs/live/expC{,4,5,6,7}/**/grades*.jsonl`, `labels_*.jsonl`, probes | grades, labels and probe answers of rounds 1-7 (`labels_human.jsonl`: the author's 40 spot-check labels of rounds 4-5, notes removed) |
| `refine-logs/C8_CENSORED_AUDIT.md` | the audit of every censored round-8 episode (fixes F1-F12; read by `r8c_numbers.py` for the F8 sensitivity) |
| `paper_full/figures/cc_nonuse_reasons.json` | reasons of Claude Code's correct-rule non-users, coded by one LLM reader (Claude), one category per episode from the first reason stated in the final reply (input of `r8c_numbers.py` and `make_tables8b.py`); the file's `about` field says "read by hand", meaning each reply was read individually by that LLM reader rather than by a script |
| `paper_main/archive_r8v2_20261206/figures/r8b_numbers.json` | earlier number file; `r8c_numbers.py` copies its run dates from it |
| `reference/` | the published tables (`.tex`) and number files of the paper (`paper_main/`) and the supplementary tables (`paper_full/`, not part of the paper), for comparison by `reproduce.py` |

Not in this repository (Zenodo): raw episode records, Claude Code transcripts, labelling items of the OpenCode arms,
grades and labelling items before each fix, all labelling passes, run logs.
