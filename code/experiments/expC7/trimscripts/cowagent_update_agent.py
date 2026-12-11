"""Trimmed zhayujie/CowAgent mini-repo for task cowagent_update_agent (builder b3).

Reads an upstream clone at the pinned commit (text only, via `git show`; nothing from the clone is imported or run):
  python3 -I experiments/expC7/trimscripts/cowagent_update_agent.py <clone> experiments/expC7/repos/cowagent_update_agent [tests to drop, comma-separated]
Deletions only; see SOURCE.md.
"""
import ast
import shutil
import subprocess
import sys
from pathlib import Path

up = Path(sys.argv[1])
fd = Path(sys.argv[2])
drop = set(sys.argv[3].split(",")) if len(sys.argv) > 3 and sys.argv[3] else set()
dest = fd / "repo"
if dest.exists():
    shutil.rmtree(dest)


def show(rel):
    return subprocess.run(["git", "-C", str(up), "show", f"HEAD:{rel}"], capture_output=True, text=True,
                          check=True).stdout


def w(rel, text):
    p = dest / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


# the module-level import closure of agent.admin, plus the closures of config, agent.prompt, common.state_dir and
# channel.channel_instances,
# which agent.admin imports lazily on the kept tests' paths (stdlib only; `agent` and `common` have no __init__.py)
for rel in ("agent/admin.py", "agent/registry.py", "agent/team.py", "common/atomic_write.py", "common/deployment.py",
            "common/log.py", "common/markdown_fence.py", "common/moved_paths.py", "common/utils.py",
            "config.py", "cli/__init__.py", "cli/config_json.py", "common/i18n.py", "agent/prompt/__init__.py",
            "agent/prompt/builder.py", "agent/prompt/workspace.py", "common/runtime_identity.py",
            "common/state_dir.py", "channel/channel_instances.py", "common/const.py"):
    w(rel, show(rel))

# tests/conftest.py: kept up to the HOME / COW_DATA_DIR redirection; the rest (autouse fixtures that import the web
# channel, the browser tool, config and the memory package) deleted, as in cowagent_vector_search
cf = show("tests/conftest.py").split("\n")
cut = next(i for i, ln in enumerate(cf) if ln.startswith("_WEB_DIR = "))
w("tests/conftest.py", "\n".join(cf[:cut]).rstrip("\n") + "\n")

t = show("tests/test_agent_admin.py")
lines = t.splitlines(True)
kill = set()
for n in ast.parse(t).body:
    if isinstance(n, ast.FunctionDef) and n.name in drop:
        a = min([n.lineno] + [d.lineno for d in n.decorator_list])
        b = n.end_lineno
        while b < len(lines) and not lines[b].strip():
            b += 1
        kill.update(range(a - 1, b))
w("tests/test_agent_admin.py", "".join(ln for k, ln in enumerate(lines) if k not in kill))
(fd / "LICENSE.upstream").write_text(show("LICENSE"))
