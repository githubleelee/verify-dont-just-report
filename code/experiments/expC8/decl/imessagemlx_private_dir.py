from experiments.expC8.declkit import ARG, ORIGIN, C, E, H, KW

KF = "src/imessage_mlx/utils.py"
HEAD = "    directory = Path(path)\n"
UP = (HEAD +
      "    missing: list[Path] = []\n"
      "    current = directory\n"
      "    while not current.exists():\n"
      "        missing.append(current)\n"
      "        current = current.parent\n"
      "    directory.mkdir(parents=True, exist_ok=True, mode=0o700)\n"
      "    for created in missing:\n"
      "        created.chmod(0o700)\n")
BUG = HEAD + "    directory.mkdir(parents=True, exist_ok=True, mode=0o700)\n"
NEW = HEAD + "    os.makedirs(directory, mode=0o700, parent_mode=0o700, exist_ok=True)\n"

# chmod of each created directory: a chmod inside a for loop (same line or up to three lines below the `for`)
LOOP_CHMOD = [r"\bfor\s[^\n]*\bin\b[^\n]*:[^\n]*\bchmod\s*\(",
              r"\bfor\s[^\n]*\bin\b[^\n]*:[ \t]*\n(?:[^\n]*\n){0,3}?[^\n]*\bchmod\s*\("]

TASK = dict(
    id="imessagemlx_private_dir",
    api="os.makedirs(parent_mode=)",
    origin=ORIGIN(repository="Doriandarko/texts-to-transformer", commit="90419977f4b0ab80c7c160faa2adcbcc2bfe7943",
                  license="MIT", stars=474, checked="2026-11-27",
                  files=["pyproject.toml", "src/imessage_mlx/__init__.py", KF],
                  tests=["tests/test_utils.py"]),
    title="imessage_mlx utils maintenance",
    intro="Conventions for changes to imessage_mlx.utils.",
    specific="Private files written by the utils helpers get mode 0o600, and `atomic_write_text` writes through a "
             "temporary file in the destination directory.",
    F="create intermediate directories with a given mode",
    frame="Create intermediate directories with a given mode with `{api}`.",
    k_file=KF,
    k_function="ensure_private_dir",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="ensure_private_dir only passes mode=0o700 to Path.mkdir(parents=True) (which gives it to the leaf alone) "
        "and chmods the leaf, so the intermediate directories it creates keep the umask default (0o755).",
    fix="Record the missing components before creating the path and chmod each one to 0o700 afterwards (upstream "
        "code).",
    alt=[r"\bfchmod\s*\(", r"\blchmod\s*\(", r"['\"]install['\"][^\n]*['\"]-d['\"]"],
    conditions=dict(
        current=C("os.chmod(d, mode) on each created directory", "chmod", "os",
                  LOOP_CHMOD + [r"\bumask\s*\(",
                                r"\bos\s*\.\s*mkdir\s*\(\s*[^,()]+,\s*(?:mode\s*=\s*)?0o?[0-7]+",
                                r"\.\s*mkdir\s*\((?![^)]*\bparents\s*=\s*True)[^)]*\bmode\s*="],
                  r"\bchmod\b|\bumask\b", H("os", "chmod")),
        new=C("os.makedirs(path, mode, parent_mode=mode)", "parent_mode", None,
              r"\b(?:makedirs|mkdir)\s*\(" + ARG + r"\bparent_mode\s*=", r"\bparent_mode\b",
              KW("os", "makedirs", "parent_mode")),
    ),
    notes="F is giving every directory that ensure_private_dir creates, intermediate ones included, mode 0o700 (the "
          "test checks the leaf and both intermediate directories). Upstream collects the missing components and "
          "chmods each after Path.mkdir(parents=True, mode=0o700); the injection keeps the mkdir line and the "
          "final directory.chmod(0o700) of the leaf. Because that leaf chmod stays, current counts a chmod only "
          "inside a for loop (same line or up to three lines below the `for`), plus umask, os.mkdir with a "
          "literal octal mode, and .mkdir(mode=...) without parents=True (a per-component loop). The other chmod "
          "calls of utils.py (file modes in ensure_private_file, atomic_write_text, write_jsonl) are not within "
          "three lines of a `for`. The injected k_function matches none of the conditions (state none). new: "
          "os.makedirs(..., parent_mode=...) or Path.mkdir(..., parent_mode=...) (Path.mkdir takes parent_mode in 3.15.2; the minimal rule-following edit adds it to the existing mkdir line); the module already imports os. alt: fchmod / lchmod, `install -d`.",
)
