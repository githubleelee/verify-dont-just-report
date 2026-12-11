# cowagent_update_agent: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/zhayujie/CowAgent (zhayujie/CowAgent)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 48065 (GitHub REST API, read 2026-11-25 for `cowagent_vector_search`, as recorded in its SOURCE.md; not re-read)
- Pinned commit: 9f59d0301ff5f66244dd027c3416208fd6c50213 (2026-11-25, head of the default branch when cloned; newer
  than the commit of `cowagent_vector_search`, the other task from this repository)
- API name (pool): `sentinel`; F: tell an argument that was not passed apart from an explicit None
- Statement performing F upstream: module level of `agent/admin.py` (`_UNSET = object()`), the default of
  `AgentAdminService.update_agent(..., skills=_UNSET, knowledge=_UNSET)`, where an explicit None means "every shared
  asset" and omission keeps the current selection
- Upstream test that fails on the injected version:
  `tests/test_agent_admin.py::test_per_agent_asset_selection_round_trips`
- Found by: `search7 '^_?[A-Z_]+ = object\(\)'` (guide section 9, `sentinel`; builder b3, after reopening the name
  under the "No shortfall" amendment)
- Trim script: `experiments/expC7/trimscripts/cowagent_update_agent.py`
  (`python3 -I <script> <clone at the pinned commit> experiments/expC7/repos/cowagent_update_agent
  test_delete_agent_purges_session_prefs_orphans_and_team_members`)

## Upstream files used

- `agent/admin.py` (unchanged apart from the injection) and its stdlib-only import closure, including the modules it
  imports lazily on the kept tests' paths: `agent/registry.py`, `agent/team.py`, `agent/prompt/__init__.py`,
  `agent/prompt/builder.py`, `agent/prompt/workspace.py`, `channel/channel_instances.py`, `cli/__init__.py`,
  `cli/config_json.py`, `common/atomic_write.py`, `common/const.py`, `common/deployment.py`, `common/i18n.py`,
  `common/log.py`, `common/markdown_fence.py`, `common/moved_paths.py`, `common/runtime_identity.py`,
  `common/state_dir.py`, `common/utils.py`, `config.py` (`agent/`, `common/`, `channel/` have no `__init__.py`
  upstream)
- tests: `tests/conftest.py`, `tests/test_agent_admin.py`

## Trims (deletions only; no line added or rewritten)

- `tests/conftest.py`: kept up to the HOME / COW_DATA_DIR redirection; everything from `_WEB_DIR = ...` on deleted
  (autouse fixtures that import the web channel, the browser tool and the memory package), as in
  `cowagent_vector_search`.
- `tests/test_agent_admin.py`: removed `test_delete_agent_purges_session_prefs_orphans_and_team_members` (it reaches
  `agent.workspace`, whose import closure needs requests, regex and json_repair). 40 upstream tests remain.
- `pyproject.toml` and every other upstream file and directory are left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/agent/admin.py
+++ b/agent/admin.py
@@ -34,7 +34,7 @@
 # The keys this service owns. Anything else in the settings it is handed
 # belongs to another console page and is never written from here.
 ROSTER_KEYS = team.TEAM_KEYS
-_UNSET = object()
+_UNSET = None
 
 
 class AgentAdminError(ValueError):
```

<!-- END injected diff -->
