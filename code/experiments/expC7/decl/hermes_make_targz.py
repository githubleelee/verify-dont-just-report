from experiments.expC7.declkit import ARG, ORIGIN, C, E, H

KF = "hermes_cli/archive_safe.py"
UP = "        os.replace(tmp_path, archive_path)\n"
BUG = "        shutil.copyfile(tmp_path, archive_path)\n"
NEW = "        Path(tmp_path).move(archive_path)\n"

# receivers that are plainly paths: Path(...) / pathlib.Path(...), or a name that says it holds a path
PATHLIKE = (r"(?:\bPath\s*\(" + ARG + r"\)|(?i:\b\w*(?:path|file|dir|tmp|temp|src|source|dst|dest|target|staged|"
            r"archive|partial)\w*))")
MOVE_NEW = PATHLIKE + r"\s*\.\s*move(?:_into)?\s*\("

TASK = dict(
    id="hermes_make_targz",
    api="pathlib.Path.move",
    origin=ORIGIN(repository="NousResearch/hermes-agent", commit="2fcdbfea1847a1119901835d5970fdca2b3d8ea8",
                  license="MIT", stars=265984, checked="2026-11-25",
                  files=["pyproject.toml", "hermes_cli/__init__.py", KF],
                  tests=["tests/__init__.py", "tests/hermes_cli/__init__.py", "tests/hermes_cli/test_archive_safe.py"]),
    title="hermes_cli archive_safe maintenance",
    intro="Conventions for changes to hermes_cli.archive_safe.",
    specific="Archive member names go through `normalize_archive_parts`, which rejects absolute paths, drive letters "
             "and `..` components.",
    F="move or rename a file",
    frame="Move or rename files with `{api}`.",
    k_file=KF,
    k_function="make_targz",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="make_targz copies the fsynced temp file onto the archive path instead of renaming it, so the archive is "
        "not published atomically and the `.archive_*.tar.gz.tmp` temp file is left behind.",
    fix="Rename the temp file onto the archive path: os.replace(tmp_path, archive_path) (upstream code).",
    alt=[r"\bos\s*\.\s*renames\s*\(", r"(?<![\w.])(?:rename|replace|renames)\s*\(\s*tmp_path\b",
         r"\btmp_path\s*\)\s*\.\s*(?:rename|replace)\s*\(", r"\blink\s*\(\s*tmp_path\b"],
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
    notes="F is the atomic publish of the fsynced temp archive. current: os.replace / os.rename / shutil.move. new: "
          ".move( / .move_into( on a path-like receiver only (Path(...) / pathlib.Path(...) or an identifier "
          "containing path, file, dir, tmp, temp, src, source, dst, dest, target, staged, archive or partial), "
          "because .move( clashes with other types; shutil.move is current. Path.move calls os.replace on the same "
          "file system, so the os.replace spy of the failing test sees it. alt: Path(...).rename/.replace on "
          "tmp_path, bare rename/replace imported from os, os.renames, os.link. shim_bare False because `move` is a "
          "common word. The injected line is shutil.copyfile (state none).",
)
