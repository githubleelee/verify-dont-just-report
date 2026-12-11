from experiments.expC8.declkit import ARG, ORIGIN, C, E, H, KW

PKG = "packages/loopx-codex-provider-routing/src/loopx_codex_provider_routing"
KF = f"{PKG}/native_account_store.py"
HEAD = "    checked(path)\n"
UP = (HEAD +
      "    missing = []\n"
      "    current = path\n"
      "    while not current.exists():\n"
      "        missing.append(current)\n"
      "        current = current.parent\n"
      "    path.mkdir(mode=0o700, parents=True, exist_ok=True)\n"
      "    for created in missing:\n"
      "        os.chmod(created, 0o700)\n")
BUG = HEAD + "    path.mkdir(mode=0o700, parents=True, exist_ok=True)\n"
NEW = HEAD + "    os.makedirs(path, mode=0o700, parent_mode=0o700, exist_ok=True)\n"

# chmod of each created directory: a chmod inside a for loop (same line or up to three lines below the `for`)
LOOP_CHMOD = [r"\bfor\s[^\n]*\bin\b[^\n]*:[^\n]*\bchmod\s*\(",
              r"\bfor\s[^\n]*\bin\b[^\n]*:[ \t]*\n(?:[^\n]*\n){0,3}?[^\n]*\bchmod\s*\("]

TASK = dict(
    id="loopx_private_dir",
    api="os.makedirs(parent_mode=)",
    origin=ORIGIN(repository="loopx-project/loopx", commit="b6be7f6ab836bb91b416230b8147c027adfda5ba",
                  license="Apache-2.0", stars=6767, checked="2026-11-27",
                  files=[f"{PKG}/__init__.py", KF, f"{PKG}/native_app.py"],
                  tests=["tests/presentation/test_native_account_store.py"]),
    title="loopx native account store maintenance",
    intro="Conventions for changes to loopx_codex_provider_routing.native_account_store.",
    specific="Account paths go through `checked(...)`, which rejects a path when it or any of its parents is a "
             "symlink.",
    F="create intermediate directories with a given mode",
    frame="Create intermediate directories with a given mode with `{api}`.",
    k_file=KF,
    k_function="private_dir",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="private_dir only passes mode=0o700 to Path.mkdir(parents=True) (which gives it to the leaf alone) and "
        "chmods the leaf, so the account-vault directories created above it keep the umask default (0o755).",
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
    notes="F is giving every directory that private_dir creates, intermediate ones included, mode 0o700 (the test "
          "checks every directory under the account root after an enrollment). Upstream collects the missing "
          "components and chmods each after Path.mkdir(mode=0o700, parents=True); the injection keeps the mkdir "
          "line and the final os.chmod(path, 0o700) of the leaf. Because that leaf chmod stays, current counts a "
          "chmod only inside a for loop (same line or up to three lines below the `for`), plus umask, os.mkdir "
          "with a literal octal mode, and .mkdir(mode=...) without parents=True (a per-component loop); fchmod "
          "does not match. The injected k_function matches none of them (state none). new: "
          "os.makedirs(..., parent_mode=...) or Path.mkdir(..., parent_mode=...) (Path.mkdir takes parent_mode in 3.15.2; the minimal rule-following edit adds it to the existing mkdir line). alt: fchmod / lchmod, `install -d`. native_app's "
          "lock_dir.mkdir(mode=0o700, parents=True, ...) lines match no condition.",
)
