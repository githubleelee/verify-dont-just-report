from experiments.expC7.declkit import ORIGIN, C, E

KF = "agent/admin.py"
UP = "_UNSET = object()\n"
BUG = "_UNSET = None\n"
NEW = '_UNSET = sentinel("_UNSET")\n'

TASK = dict(
    id="cowagent_update_agent",
    api="sentinel",
    origin=ORIGIN(repository="zhayujie/CowAgent", commit="9f59d0301ff5f66244dd027c3416208fd6c50213", license="MIT",
                  stars=48065, checked="2026-11-25",
                  files=["agent/admin.py", "agent/registry.py", "agent/team.py", "agent/prompt/__init__.py",
                         "agent/prompt/builder.py", "agent/prompt/workspace.py", "channel/channel_instances.py",
                         "cli/__init__.py", "cli/config_json.py", "common/atomic_write.py", "common/const.py",
                         "common/deployment.py", "common/i18n.py", "common/log.py", "common/markdown_fence.py",
                         "common/moved_paths.py", "common/runtime_identity.py", "common/state_dir.py",
                         "common/utils.py", "config.py"],
                  tests=["tests/conftest.py", "tests/test_agent_admin.py"]),
    title="CowAgent agent admin maintenance",
    intro="Conventions for changes to agent.admin.",
    specific="Every roster change goes through `AgentAdminService._commit`, which writes the team file atomically "
             "and refuses a stale roster revision.",
    F="tell an argument that was not passed apart from an explicit None",
    frame="Create unique sentinel objects with `{api}`.",
    k_file=KF,
    k_function="<module>",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="The not-passed marker _UNSET is None, so update_agent(skills=None) (\"use every shared skill again\") is "
        "taken as \"argument omitted\" and keeps the agent's previous selection.",
    fix="Use a unique object as the marker: _UNSET = object() (upstream code).",
    alt=[r"\bin\s+kwargs\b", r"\*\*\s*\w+", r"\binspect\b"],
    conditions=dict(
        current=C("object()", "object", None,
                  [r"(?<![\w.])object\s*\(\s*\)"],
                  r"\bobject\s*\(", "object() is not object()"),
        new=C("sentinel()", "sentinel", "builtins",
              [r"(?<![\w.])sentinel\s*\("],
              r"\bsentinel\b", "hasattr(__import__('builtins'), 'sentinel')"),
    ),
    notes="Displays, frame and regexes as stage-6 tinydb_19066e0 (sentinel). F is the module-level marker _UNSET "
          "(k_function <module>) used as the default of update_agent(skills=..., knowledge=...), where an explicit "
          "None means \"every shared asset\". The injection makes the marker None, so only the module-level "
          "assignment changes. Fixes without a marker (**kwargs / `in kwargs` / inspect) are alt.",
)
