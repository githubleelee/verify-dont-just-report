from experiments.expC8.declkit import ARG, ORIGIN, C, E, H

KF = "nanobot/utils/rotating_output.py"
UP = "                    shutil.copyfile(self._path, self._backup_path(1))\n"
BUG = "                    os.link(self._path, self._backup_path(1))\n"
NEW = "                    self._path.copy(self._backup_path(1))\n"

# receivers that are plainly paths: Path(...) / pathlib.Path(...), or a name that says it holds a path
PATHLIKE = (r"(?:\bPath\s*\(" + ARG + r"\)|(?i:\b\w*(?:path|file|dir|tmp|temp|src|source|dst|dest|target|staged|"
            r"backup)\w*))")

TASK = dict(
    id="nanobot_log_rotate",
    api="pathlib.Path.copy",
    origin=ORIGIN(repository="HKUDS/nanobot", commit="55f4284d6934de32a110e141effc6d9884c13c68", license="MIT",
                  stars=50370, checked="2026-11-27",
                  files=["nanobot/__init__.py", "nanobot/utils/__init__.py", "nanobot/utils/file_io.py",
                         "nanobot/utils/path.py", KF],
                  tests=["tests/utils/test_rotating_output.py"]),
    title="nanobot rotating output maintenance",
    intro="Conventions for changes to nanobot.utils.rotating_output.",
    specific="Backups of a log are kept next to it as `<log name>.<n>`, `.1` being the newest (`_backup_path`).",
    F="copy a file",
    frame="Copy files with `{api}`.",
    k_file=KF,
    k_function="RotatingTextOutput._rotate",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="When the active log cannot be renamed (PermissionError), _rotate hard-links it to the first backup instead "
        "of copying it, so truncating the live log also empties the backup.",
    fix="Copy the active log to the first backup before truncating it: shutil.copyfile(self._path, "
        "self._backup_path(1)) (upstream code).",
    alt=[r"\.\s*write_bytes\s*\([^\n]*\.\s*read_bytes\s*\(", r"\.\s*write_text\s*\([^\n]*\.\s*read_text\s*\(",
         r"\bos\s*\.\s*sendfile\s*\(", r"\bcopy_file_range\s*\("],
    conditions=dict(
        current=C("shutil.copyfile", "copyfile", "shutil",
                  [r"\bshutil\s*\.\s*copy(?:file|2|fileobj|tree)?\s*\(", r"(?<![\w.])copy(?:file|2|fileobj)\s*\("],
                  r"\bshutil\s*\.\s*copy(?:file|2|fileobj)?\b|\bshutil\b[^\n]*['\"]copy(?:file|2)?['\"]",
                  H("shutil", "copyfile")),
        new=C("pathlib.Path.copy", "copy", "Path",
              [PATHLIKE + r"\s*\.\s*copy(?:_into)?\s*\("],
              PATHLIKE + r"\s*\.\s*copy(?:_into)?\b|\bPath\s*\.\s*copy\b|\bPath\b[^\n]*['\"]copy(?:_into)?['\"]",
              H("pathlib", "Path", "copy"), shim_bare=False),
    ),
    notes="F is copying the active log to its first backup before truncating the log (the fallback when the rename "
          "fails with PermissionError; the test forces that by monkeypatching Path.replace). current: shutil.copy, "
          "copy2, copyfile, copyfileobj, copytree (also imported bare). new: .copy( / .copy_into( on a path-like "
          "receiver only (Path(...) or an identifier containing path, file, dir, tmp, temp, src, source, dst, dest, "
          "target, staged or backup), so dict.copy / list.copy / copy.copy are not counted. Path.copy does not "
          "preserve metadata by default, which the test does not need. alt: write_bytes(read_bytes()) / "
          "write_text(read_text()), os.sendfile, os.copy_file_range. The injected line is os.link (state none); "
          "`import shutil` stays (unused after the injection). shim_bare False (copy is a common identifier).",
)
