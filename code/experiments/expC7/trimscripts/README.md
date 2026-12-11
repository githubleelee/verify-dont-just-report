# Trim scripts of the exemplar mini-repositories (provenance)

Each script reads an upstream clone (text only; nothing from the clone is imported or run) and writes the trimmed
UPSTREAM state into `repos/<id>/repo/` plus `repos/<id>/LICENSE.upstream`; `inject7` then applies the injection.
Run with `python3 -I`, the clone at the pinned commit given in `repos/<id>/SOURCE.md`:

    python3 -I experiments/expC7/trimscripts/mk_fklearn.py <clone of nubank/fklearn> experiments/expC7/repos/fklearn_ndcg_sort/repo
    python3 -I experiments/expC7/trimscripts/mk_gttools.py <clone of TrevisanGMW/gt-tools> experiments/expC7/repos/gttools_filter_elements/repo "<comma-separated test names to drop, see SOURCE.md>"
    python3 -I experiments/expC7/trimscripts/mk_schematics.py <clone of schematics/schematics> experiments/expC7/repos/schematics_date_type/repo
    .venv/bin/python -m experiments.expC7.inject7 <id>

`trim.keep_defs` keeps named top-level definitions (with decorators, optionally minus given decorator lines).
