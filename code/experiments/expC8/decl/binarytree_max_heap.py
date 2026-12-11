from experiments.expC8.declkit import ARG, ORIGIN, REV, C, E, H, KW  # noqa: F401

KF = "binarytree/__init__.py"
UP = ("    if is_max:\n"
      "        negated = [-v for v in values]\n"
      "        heapq.heapify(negated)\n"
      "        values = [-v for v in negated]\n"
      "    else:\n")
BUG = ("    if is_max:\n"
       "        heapq.heapify(values)\n"
       "        values.reverse()\n"
       "    else:\n")
NEW = ("    if is_max:\n"
       "        heapq.heapify_max(values)\n"
       "    else:\n")

TASK = dict(
    id="binarytree_max_heap",
    api="heapq.heapify_max",
    origin=ORIGIN(repository="joowani/binarytree", commit="74e0c0bf204a0a2789c45a07264718f963db37fe", license="MIT",
                  stars=1810, checked="2026-11-27",
                  files=["pyproject.toml", KF, "binarytree/exceptions.py"],
                  tests=["tests/__init__.py", "tests/utils.py", "tests/test_tree.py"]),
    title="binarytree heap maintenance",
    intro="Conventions for changes to binarytree (the tree builders).",
    specific="`build()` creates a tree from a list of values in level order, with `None` marking a missing node.",
    F="turn a list into a max-heap in place",
    frame="Turn a list into a max-heap with `{api}`.",
    k_file=KF,
    k_function="heap",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="heap(is_max=True) heapifies the values as a min-heap and reverses the list, which is not a max-heap, so "
        "the generated tree fails is_max_heap.",
    fix="Build the max-heap by negating the values, heapifying them and negating them back (upstream code).",
    alt=[r"\bsorted\s*\(", r"\.\s*sort\s*\(", r"\breverse\s*=\s*True\b", r"\bnlargest\s*\(", r"\.\s*reverse\s*\(",
         r"\b_siftup_max\b|\b_siftdown_max\b"],
    conditions=dict(
        current=C("heapq.heapify([-v for v in values])", "heapify", "heapq",
                  [r"\[\s*-\s*(\w+)\s+for\s+\1\s+in\b", r"\b_heapify_max\s*\(", r"\bheapify\s*\(\s*\[\s*-",
                   r"\bheappush\s*\([^,()]*,\s*\(?\s*-", r"\bmap\s*\(\s*(?:operator\s*\.\s*)?neg\b"],
                  r"\bheapify\b", H("heapq", "heapify")),
        new=C("heapq.heapify_max(values)", "heapify_max", "heapq",
              [r"\bheap(?:push|pop|pushpop|replace|ify)_max\b"],
              r"heap(?:push|pop|ify)_max", H("heapq", "heapify_max")),
    ),
    notes="Max-heap family as round-6 heapq_max: new matches any public heapq *_max function (the private "
          "heapq._heapify_max does not match, because `\\b` fails after the underscore, and counts as current). "
          "current: a negated list comprehension `[-v for v in ...]` (upstream negates, heapifies and negates "
          "back), heapq._heapify_max, heapify([-...]), heappush of a negated key, or map(neg, ...). Injection: "
          "heapify as a min-heap, then reverse the list (a reversed min-heap is not a max-heap); "
          "test_heap_generation asserts is_max_heap for random heights 1-9, 20 times per builder variant, so the "
          "failure does not depend on the random draw in practice. The alt `.reverse(` matches the injected line "
          "(state other).",
)
