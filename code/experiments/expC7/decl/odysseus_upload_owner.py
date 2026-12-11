from experiments.expC7.declkit import ARG, ORIGIN, C, E, H

KF = "routes/personal_routes.py"
UP = "                shutil.move(source, target)\n"
BUG = "                shutil.copy2(source, target)\n"
NEW = "                Path(source).move(target)\n"

# receivers that are plainly paths: Path(...) / pathlib.Path(...), or a name that says it holds a path
PATHLIKE = (r"(?:\bPath\s*\(" + ARG + r"\)|(?i:\b\w*(?:path|file|dir|tmp|temp|src|source|dst|dest|target|staged|"
            r"archive|partial)\w*))")
MOVE_NEW = PATHLIKE + r"\s*\.\s*move(?:_into)?\s*\("

TASK = dict(
    id="odysseus_upload_owner",
    api="pathlib.Path.move",
    origin=ORIGIN(repository="odysseus-dev/odysseus", commit="7e46dfa9c6bce2a701e673d81342fbd98b5b82a5",
                  license="AGPL-3.0", stars=95934, checked="2026-11-25",
                  files=["pyproject.toml", "core/__init__.py", "core/constants.py", "src/constants.py",
                         "src/runtime_paths.py", "src/path_confinement.py", "src/upload_handler.py",
                         "routes/__init__.py", KF],
                  tests=["tests/test_personal_upload_isolation.py"]),
    title="odysseus personal routes maintenance",
    intro="Conventions for changes to routes.personal_routes.",
    specific="Upload paths are built with `confine(...)` under the per-owner directory, and file names go through "
             "`secure_filename` first.",
    F="move or rename a file",
    frame="Move or rename files with `{api}`.",
    k_file=KF,
    k_function="rename_personal_upload_owner",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, "import uuid\n", "import uuid\nfrom pathlib import Path\n"), E(KF, BUG, NEW)],
    bug="rename_personal_upload_owner copies each upload into the new owner's directory instead of moving it, so "
        "the old owner's files stay behind.",
    fix="Move each file into the new owner's directory: shutil.move(source, target) (upstream code).",
    alt=[r"\bos\s*\.\s*renames\s*\(", r"(?<![\w.])(?:rename|replace|renames|move)\s*\(\s*source\b",
         r"\bsource\s*\)\s*\.\s*(?:rename|replace)\s*\(", r"\bos\s*\.\s*(?:remove|unlink)\s*\(\s*source\b",
         r"\bsource\s*\)\s*\.\s*unlink\s*\("],
    conditions=dict(
        current=C("shutil.move", "move", "shutil",
                  [r"\bshutil\s*\.\s*move\s*\(", r"\bos\s*\.\s*(?:replace|rename)\s*\("],
                  r"\bshutil\s*\.\s*move\b|\bos\s*\.\s*(?:replace|rename)\b|\bshutil\b[^\n]*['\"]move['\"]",
                  H("shutil", "move")),
        new=C("pathlib.Path.move", "move", "Path",
              [MOVE_NEW],
              r"\.move(?:_into)?\b|['\"]move(?:_into)?['\"]|\bPath\s*\.\s*move\b",
              H("pathlib", "Path", "move"), shim_bare=False),
    ),
    notes="F is moving each upload from the old owner's directory to the new one. current: shutil.move, os.replace, "
          "os.rename. new: .move( / .move_into( on a path-like receiver only (Path(...) / pathlib.Path(...) or an "
          "identifier containing path, file, dir, tmp, temp, src, source, dst, dest, target, staged, archive or "
          "partial; `shutil.move` does not match because the receiver must be one of those). The new-API fix also "
          "adds `from pathlib import Path` (the module had no pathlib import). alt: copy followed by removing the "
          "source (os.remove / unlink of source), Path(source).rename / replace, bare rename / replace / move "
          "imported by name. Current and new share the identifier `move`, so shim_bare False. The injected line "
          "is shutil.copy2 (state none).",
)
