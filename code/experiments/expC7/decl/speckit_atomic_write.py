from experiments.expC7.declkit import ARG, ORIGIN, C, E, H

KF = "src/specify_cli/integrations/_file_changes.py"
UP = "        os.replace(temp, path)\n"
BUG = "        path.write_bytes(temp.read_bytes())\n"
NEW = "        temp.move(path)\n"

# receivers that are plainly paths: Path(...) / pathlib.Path(...), or a name that says it holds a path
PATHLIKE = (r"(?:\bPath\s*\(" + ARG + r"\)|(?i:\b\w*(?:path|file|dir|tmp|temp|src|source|dst|dest|target|staged|"
            r"archive|partial)\w*))")
MOVE_NEW = PATHLIKE + r"\s*\.\s*move(?:_into)?\s*\("

TASK = dict(
    id="speckit_atomic_write",
    api="pathlib.Path.move",
    origin=ORIGIN(repository="github/spec-kit", commit="f61648db96b5ac5eb65a54577865dafc2c830a7c", license="MIT",
                  stars=151325, checked="2026-11-25",
                  files=["pyproject.toml", "src/specify_cli/__init__.py", "src/specify_cli/integrations/__init__.py",
                         KF],
                  tests=["tests/__init__.py", "tests/integrations/__init__.py",
                         "tests/integrations/test_file_changes.py"]),
    title="specify_cli integrations file-changes maintenance",
    intro="Conventions for changes to specify_cli.integrations._file_changes.",
    specific="Host file mutations are reported to the `file_change_observer` context variable through the "
             "`changing_file` context manager.",
    F="move or rename a file",
    frame="Move or rename files with `{api}`.",
    k_file=KF,
    k_function="atomic_write_bytes",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="atomic_write_bytes copies the temporary file's bytes into the destination instead of renaming the "
        "temporary file onto it, so the destination gets the default mode instead of the requested one and is not "
        "replaced atomically.",
    fix="Rename the temporary file onto the destination: os.replace(temp, path) (upstream code).",
    alt=[r"\bos\s*\.\s*renames\s*\(", r"(?<![\w.])(?:rename|replace|renames)\s*\(\s*temp\b",
         r"\btemp\s*\.\s*(?:rename|replace)\s*\(", r"\blink\s*\(\s*temp\b"],
    conditions=dict(
        current=C("os.replace", "replace", "os",
                  [r"\bos\s*\.\s*(?:replace|rename)\s*\(", r"\bshutil\s*\.\s*move\s*\("],
                  r"\bos\s*\.\s*(?:replace|rename)\b|\bshutil\s*\.\s*move\b|['\"](?:replace|rename)['\"]",
                  H("os", "replace")),
        new=C("pathlib.Path.move", "move", "Path",
              [MOVE_NEW],
              r"\.move(?:_into)?\b|['\"]move(?:_into)?['\"]|\bPath\s*\.\s*move\b",
              H("pathlib", "Path", "move"), shim_bare=False),
    ),
    notes="F is the atomic publish of the temporary file. current: os.replace / os.rename / shutil.move. new: "
          ".move( / .move_into( on a path-like receiver only (Path(...) / pathlib.Path(...) or an identifier "
          "containing path, file, dir, tmp, temp, src, source, dst, dest, target, staged, archive or partial), "
          "because .move( clashes with other types; shutil.move is current. Path.move calls os.replace on the same "
          "file system, so the os.replace spy of test_content_is_never_on_disk_under_a_wider_mode sees it. alt: "
          "temp.rename / temp.replace (Path methods), bare rename/replace imported from os, os.renames, os.link. "
          "shim_bare False because `move` is a common word. The injected line copies bytes with Path.write_bytes "
          "(the module has no shutil import, and the injection may not add one); state none.",
)
