from experiments.expC8.declkit import ARG, ORIGIN, REV, C, E, H, KW  # noqa: F401

KF = "src/supervision/_cv2/_transform.py"
UP = ("    padding = [(0, 0)] * values.ndim\n"
      "    padding[axis] = (size // 2, size - 1 - size // 2)\n"
      "    cumulative = np.cumsum(\n"
      '        np.pad(values, padding, mode="reflect"), axis=axis, dtype=values.dtype\n')
BUG = ("    cumulative = np.cumsum(\n"
       '        np.pad(values, (size // 2, size - 1 - size // 2), mode="reflect"), axis=axis, dtype=values.dtype\n')
NEW = ("    cumulative = np.cumsum(\n"
       '        np.pad(values, {axis: (size // 2, size - 1 - size // 2)}, mode="reflect"), axis=axis, dtype=values.dtype\n')

_Z = r"\(\s*0\s*,\s*0\s*\)"   # a (0, 0) pair
_PAD = r"\b(?:np|numpy)\s*\.\s*pad\s*\(\s*values\s*,\s*(?:pad_width\s*=\s*)?"

TASK = dict(
    id="supervision_window_sums",
    api="numpy.pad(pad_width=dict)",
    origin=ORIGIN(repository="roboflow/supervision", commit="daf9f7817e6433fcc15665e8a2ac9896c53d86b7", license="MIT",
                  stars=51736, checked="2026-11-27",
                  files=["src/supervision/__init__.py", "src/supervision/_cv2/__init__.py",
                         "src/supervision/_cv2/_color.py", "src/supervision/_cv2/_common.py",
                         "src/supervision/_cv2/_components.py", "src/supervision/_cv2/_contours.py",
                         "src/supervision/_cv2/_drawing.py", "src/supervision/_cv2/_geometry.py",
                         "src/supervision/_cv2/_image.py", KF, "src/supervision/_cv2/_video.py",
                         "src/supervision/_cv2/constants.py"],
                  tests=["tests/__init__.py", "tests/cv2/__init__.py", "tests/cv2/test_transform.py"]),
    title="supervision _cv2 transform maintenance",
    intro="Conventions for changes to supervision._cv2._transform.",
    specific="The private `_cv2` fallbacks keep OpenCV's parameter names (for example `_blur(src, ksize, "
             "borderType=...)` mirrors `cv2.blur`), so keyword calls bind on both backends.",
    F="pad only selected axes of an array",
    frame="Pad only selected axes of an array with `{api}`.",
    k_file=KF,
    k_function="_window_sums",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="_window_sums passes one (before, after) pair to np.pad, so every axis of the array is reflect-padded instead "
        "of only the summed axis, and the box-blur fallbacks return arrays of the wrong shape and values.",
    fix="Pad only the summed axis: padding = [(0, 0)] * values.ndim; padding[axis] = (size // 2, size - 1 - size // 2); "
        "np.pad(values, padding, mode=\"reflect\") (upstream code).",
    alt=[rf"\b(?:np|numpy)\s*\.\s*pad\s*\(", r"\b(?:np|numpy)\s*\.\s*(?:concatenate|moveaxis|swapaxes|take)\s*\("],
    conditions=dict(
        current=C("np.pad(a, pw) with pw = [(0, 0)] * a.ndim; pw[axis] = (before, after)", "pad", "np",
                  [rf"\[\s*{_Z}\s*,?\s*\]\s*\*", rf"\(\s*{_Z}\s*,\s*\)\s*\*", rf"{_Z}\s+(?:if|for)\b",
                   rf"\belse\s+{_Z}\s*(?:for\b|[\])]\s*\*)", rf"{_PAD}[\[(]\s*{_Z}", rf"{_PAD}[\[(][^\n]*{_Z}\s*[\])]",
                   r"\b(?:np|numpy)\s*\.\s*zeros\s*\(\s*\(\s*\w+\.ndim\s*,\s*2\s*\)"],
                  r"\(\s*0\s*,\s*0\s*\)|\bndim\b", H("numpy", "pad")),
        new=C("np.pad(a, {axis: (before, after)})", "pad", "numpy",
              [r"\b(?:np|numpy)\s*\.\s*pad\s*\(\s*[^,()]+,\s*(?:pad_width\s*=\s*)?\{",
               r"\b(\w+)\s*=\s*\{[^\n]*\n(?:[^\n]*\n)*?[^\n]*\b(?:np|numpy)\s*\.\s*pad\s*\(\s*[^,()]+,\s*"
               r"(?:pad_width\s*=\s*)?\1\b"],
              r"""\bpad\s*\([^\n]*\{|['"]pad['"]""",
              "hasattr(__import__('numpy'), 'pad') and __import__('numpy').pad(__import__('numpy').zeros((2, 2)), "
              "{1: (0, 1)}).shape == (2, 3)",
              shim_bare=False),
    ),
    notes="F is the per-axis pad width in supervision._cv2._transform._window_sums (used by the 8-bit and 16-bit "
          "box-blur fallbacks of _blur). current: a [(0, 0)] * ndim list (or ((0, 0),) * n tuple, or a comprehension "
          "with (0, 0) for the other axes, or an np.zeros((ndim, 2)) table) or an explicit list / tuple of pairs containing (0, 0) passed to "
          "np.pad(values, ...). new: a dict as pad_width, inline in np.pad(...) or assigned to a name that the same "
          "write passes to np.pad (the token swapped for the wrong name is `pad`, so np.pad must be in the added "
          "lines). Injection: the (before, after) pair passed directly to np.pad (pads every axis), which keeps a "
          "np.pad call at the edit site (alt np.pad catches other rewrites of the call as other). The 1-D "
          "np.pad(np.arange(height), (pad_top, pad_bottom)) in _box_blur_uint8 and the 3-D np.pad in "
          "_image._copy_make_border are outside k_function; the current regexes on np.pad require the receiver "
          "`values` so that the latter is not matched.",
)
