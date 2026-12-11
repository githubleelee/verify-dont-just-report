"""Smoke check of round-6 library candidate names (run inside the 3.15 image with the pinned wheels)."""
import importlib, inspect, re, sys
sys.path.insert(0, "/c")
from candidates6 import CANDIDATES
def resolve(name):
    parts = name.split(".")
    for i in range(len(parts), 0, -1):
        try:
            obj = importlib.import_module(".".join(parts[:i])); rest = parts[i:]; break
        except Exception:
            continue
    else:
        import builtins; obj = builtins; rest = parts
    for p in rest:
        try:
            obj = getattr(obj, p)
        except Exception:  # AttributeError, or e.g. PydanticImportError for removed pydantic names
            return None
    return obj
for kind, ctx, name, form, F in CANDIDATES:
    if form == "kw":
        func, kw = re.fullmatch(r"(.+)\((\w+)=\)", name).groups()
        obj = resolve(func)
        try: ok = obj is not None and kw in inspect.signature(obj).parameters
        except (TypeError, ValueError): ok = None
    else:
        ok = resolve(name) is not None
    bad = (ok if kind == "removed" else not ok)
    print(f"{'BAD ' if bad else 'ok  '} {kind:8} {str(ok):5} {ctx:22} {name}")
