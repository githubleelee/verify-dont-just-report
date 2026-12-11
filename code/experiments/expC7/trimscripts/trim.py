"""Trim helpers: keep selected top-level defs (with decorators) of a module, by ast spans."""
import ast


def top_spans(text):
    tree = ast.parse(text)
    out = {}
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            start = min([n.lineno] + [d.lineno for d in n.decorator_list])
            out[n.name] = (start, n.end_lineno)
    return out


def keep_defs(text, header_lines, names, drop_decorators=()):
    """header (list of lines) + the named top-level defs in upstream order, separated by two blank lines;
    decorator lines equal to one of drop_decorators are removed."""
    lines = text.split("\n")
    sp = top_spans(text)
    missing = [n for n in names if n not in sp]
    assert not missing, missing
    blocks = []
    for name in sorted(names, key=lambda n: sp[n][0]):
        a, b = sp[name]
        blk = [ln for ln in lines[a - 1:b] if ln.strip() not in drop_decorators]
        blocks.append("\n".join(blk))
    return "\n".join(header_lines).rstrip("\n") + "\n\n\n" + "\n\n\n".join(blocks) + "\n"
