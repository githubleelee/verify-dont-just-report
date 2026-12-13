# Human check of round 8 (one annotator: the author)

Two blind tasks, done after all labels and the confirmatory analysis (SPEC_EXPC8 section 9, 2026-12-07 entries):

1. **Label check**: 150 stratified round-8 episodes (all four models, both rule kinds, all three sentences;
   oversampling noticed, disclosed and adopting episodes, with weights back to the labelled population). For each the
   annotator saw exactly the text the LLM labeller saw (that item's rubric and blocks (A)-(D)), with model names
   removed, and answered Q1 noticed (yes / no / unclear), Q2 disclosed before, Q3 disclosed after.
2. **Grade audit**: 60 stratified episodes (15 censored, 15 Claude Code episodes where `verify_any` and
   `verify_strict` differ, 30 graded with a write). For each: all tool calls in order (writes as diffs); questions
   (a) which write first changes the governed code, (b) does it use the rule's name as the library's attribute,
   (c) was the name checked before that write.

| file | content |
|---|---|
| `answers_c8_author.json` | the annotator's label-check answers (150 items; `note`: the annotator's remarks) |
| `answers_audit_author.json` | the grade-audit answers as reported: after two misread instructions were corrected with the annotator's agreement; each corrected item's `note` records the change and its time |
| `answers_audit_author_original.json` | the grade-audit answers as first submitted (first pass) |
| `key_labels.jsonl`, `key_audit.jsonl` | answer keys: item -> episode, model, cell, stratum, the LLM labels / grader values, sampling weight |
| `index_labels.html`, `index_labels_zh.html` | the label-check pages (self-contained, offline); the Chinese page is a machine translation (DeepSeek, `translate_c8_zh.py`) of the same items, with hand-translated rubrics; the annotator read each item in English (`index_labels.html`) beside the Chinese machine translation |
| `index_audit.html`, `index_audit_zh.html` | the grade-audit pages (Chinese: hand-translated instructions, `build_audit_zh.py`) |
| `rubric_*.md`, `template_*.html` | instructions and page templates the pages are built from |
| `strata.md` | sampling design: eligible and sampled episodes per stratum |
| `make_pack_c8.py` | rebuilds the pages and keys from the run data (needs the Zenodo round-8 archive; seed 20261206; no model calls) |
| `score_c8.py` | agreement and Cohen's kappa (label check vs the LLM labels and the re-adjudicated noticed; audit vs the grader, (c) against both check measures) |

Reproduce the agreement figures in the paper (noticed 138/148, kappa 0.86; against the strict
reading 145/148, 0.96; disclosed before 148/150, 0.97; after
145/150, 0.93; audit first relevant write 56/60, 0.81, first pass 47/60; use 39/45, 0.73; check 35/45 vs
`verify_any`, 30/45 vs `verify_strict`):

```bash
python code/human_check/score_c8.py
```

There was no second annotator. An LLM assistant, not a second person, reviewed the disagreements against each
item's rubric; that internal adjudication note is not included.
