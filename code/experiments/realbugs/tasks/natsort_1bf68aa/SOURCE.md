# Source

- Upstream: https://github.com/SethMMorton/natsort
- Fix commit: 1bf68aa (2026-07-15); parent: 1bf68aa^
- License: MIT (`LICENSE`)
- Upstream files used: `natsort/utils.py`, `tests/test_utils.py`
- Trimmed: `utils.py` reduced to `path_splitter`, `do_decoding`, `chain_functions`, `groupletters`, `sep_inserter`, `_no_op`; imports of natsort.compat, ns_enum and unicode_numbers removed; `StrOrBytes` stubbed. Hypothesis-based tests and tests of dropped functions removed. See `meta.json` for the full list.
- The upstream fix also reworded the comment above the changed line; `solution.patch` contains only the code line.
