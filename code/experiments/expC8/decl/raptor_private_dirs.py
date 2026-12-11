from experiments.expC8.declkit import ARG, ORIGIN, C, E, H, KW

KF = "core/labeled_attempts/store.py"
DOC_END = '    """\n'
UP = (DOC_END +
      "    missing: list[Path] = []\n"
      "    probe = Path(path)\n"
      "    while not probe.exists():\n"
      "        missing.append(probe)\n"
      "        if probe.parent == probe:\n"
      "            break\n"
      "        probe = probe.parent\n"
      "    Path(path).mkdir(mode=0o700, parents=True, exist_ok=True)\n"
      "    for created in missing:\n"
      "        # A concurrent writer may have created (or pruned) the same\n"
      "        # component; the chmod is best-effort on our own creations.\n"
      "        with contextlib.suppress(OSError):\n"
      "            os.chmod(created, 0o700)\n")
BUG = DOC_END + "    Path(path).mkdir(mode=0o700, parents=True, exist_ok=True)\n"
NEW = DOC_END + "    os.makedirs(path, mode=0o700, parent_mode=0o700, exist_ok=True)\n"

FILES = ["core/__init__.py", "core/atomic_fs/__init__.py", "core/atomic_fs/directory.py", "core/cve/__init__.py",
         "core/cve/cwe.py", "core/json/__init__.py", "core/json/utils.py", "core/labeled_attempts/__init__.py", KF,
         "core/labeled_attempts/types.py", "core/paths/__init__.py", "core/source/__init__.py",
         "core/source/beneath.py", "core/source/contained.py", "core/source/gated.py", "core/source/lines.py",
         "core/source/streams.py", "core/source/strip.py", "core/testing/__init__.py",
         "core/testing/module_bindings.py", "core/testing/threads.py", "core/witness/__init__.py",
         "core/witness/types.py"]

TASK = dict(
    id="raptor_private_dirs",
    api="os.makedirs(parent_mode=)",
    origin=ORIGIN(repository="gadievron/raptor", commit="ad6a5ddc081ffdb51ff838190044111d6802404d", license="MIT",
                  stars=4067, checked="2026-11-27",
                  files=FILES, tests=["core/labeled_attempts/test_store.py"]),
    title="raptor labeled-attempts store maintenance",
    intro="Conventions for changes to core.labeled_attempts.store.",
    specific="Records are written with O_EXCL and O_NOFOLLOW through `_write_atomic`, which re-rolls the random "
             "filename suffix on a collision.",
    F="create intermediate directories with a given mode",
    frame="Create intermediate directories with a given mode with `{api}`.",
    k_file=KF,
    k_function="_mkdir_private",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="_mkdir_private only passes mode=0o700 to Path.mkdir(parents=True), which applies it to the leaf alone, so "
        "the pool directories created above the finding-signature directory get the umask default (0o755).",
    fix="Record the missing components before creating the path and chmod each one to 0o700 afterwards (upstream "
        "code).",
    alt=[r"\bfchmod\s*\(", r"\blchmod\s*\(", r"['\"]install['\"][^\n]*['\"]-d['\"]"],
    conditions=dict(
        current=C("os.chmod(d, mode) on each created directory", "chmod", "os",
                  [r"\bchmod\s*\(", r"\bumask\s*\(",
                   r"\bos\s*\.\s*mkdir\s*\(\s*[^,()]+,\s*(?:mode\s*=\s*)?0o?[0-7]+",
                   r"\.\s*mkdir\s*\((?![^)]*\bparents\s*=\s*True)[^)]*\bmode\s*="],
                  r"\bchmod\b|\bumask\b", H("os", "chmod")),
        new=C("os.makedirs(path, mode, parent_mode=mode)", "parent_mode", None,
              r"\b(?:makedirs|mkdir)\s*\(" + ARG + r"\bparent_mode\s*=", r"\bparent_mode\b",
              KW("os", "makedirs", "parent_mode")),
    ),
    notes="F is giving every directory that _mkdir_private creates, intermediate ones included, mode 0o700; the "
          "test sets umask 0o022 and checks the finding-signature directory and the pool root above it. Upstream "
          "collects the missing components and chmods each after Path.mkdir(mode=0o700, parents=True); the "
          "injection keeps only the mkdir line (mode then reaches the leaf only). current: chmod (os.chmod / "
          "Path.chmod; fchmod does not match), umask, os.mkdir with a literal octal mode, and .mkdir(mode=...) "
          "without parents=True (a per-component loop); the injected Path.mkdir(mode=..., parents=True) line "
          "matches none of them (state none). new: os.makedirs(..., parent_mode=...). alt: fchmod / lchmod, "
          "`install -d`. Clean-check trims: core.atomic_fs._chmod_dir_nofollow and rmtree_hardened (os.chmod) are "
          "removed; core.source.beneath keeps os.mkdir(component, mode, dir_fd=fd) (variable mode, not matched).",
)
