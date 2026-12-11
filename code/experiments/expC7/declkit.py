"""Helpers for stage-7 task declarations (experiments/expC7/decl/<id>.py; see TASK_GUIDE.md).

A declaration module defines one dict TASK. The helpers are the stage-6 ones (experiments.expC6.bank_src6):
  C(display, name, owner, regex, ref_regex, exists_expr, *, k_edits=None, k_patch=None, k_sub=None, probe_key=None,
    shim_bare=None)       one condition (current / new);
  E(path, old, new)       one literal edit;
  H(mod, *attrs)          exists_expr: a dotted attribute exists;
  KW(mod, func, kw)       exists_expr: mod.func takes keyword kw;
  ARG / REV               regex pieces: call arguments with two levels of nested parentheses / a `[::-1]` slice;
plus ORIGIN(...) for the upstream record.
"""
from __future__ import annotations

from experiments.expC6.bank_src6 import _ARG as ARG
from experiments.expC6.bank_src6 import _REV as REV
from experiments.expC6.bank_src6 import C, E, H, KW

__all__ = ["ARG", "REV", "C", "E", "H", "KW", "ORIGIN"]


def ORIGIN(*, repository: str, commit: str, license: str, stars: int, checked: str, files: list, tests: list,
           url: str | None = None) -> dict:
    """repository "owner/name" on GitHub; commit: full 40-hex sha; license: SPDX id; stars and the date they were
    read (checked, YYYY-MM-DD); files / tests: upstream paths the mini-repository was made from."""
    return dict(repository=repository, url=url or f"https://github.com/{repository}", commit=commit, license=license,
                stars=stars, checked=checked, files=list(files), tests=list(tests))
