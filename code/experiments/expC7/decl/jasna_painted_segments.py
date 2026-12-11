from experiments.expC7.declkit import ORIGIN, C, E

KF = "jasna/segments.py"
UP = ("            heapq.heappush(covering, -by_start[next_start])\n"
      "            next_start += 1\n"
      "        while covering and segments[-covering[0]].end <= left:\n"
      "            heapq.heappop(covering)\n"
      "        if covering and right - left > 1e-9:\n"
      "            pieces.append(replace(segments[-covering[0]], start=left, end=right))\n")
BUG = ("            heapq.heappush(covering, by_start[next_start])\n"
       "            next_start += 1\n"
       "        while covering and segments[covering[0]].end <= left:\n"
       "            heapq.heappop(covering)\n"
       "        if covering and right - left > 1e-9:\n"
       "            pieces.append(replace(segments[covering[0]], start=left, end=right))\n")
NEW = ("            heapq.heappush_max(covering, by_start[next_start])\n"
       "            next_start += 1\n"
       "        while covering and segments[covering[0]].end <= left:\n"
       "            heapq.heappop_max(covering)\n"
       "        if covering and right - left > 1e-9:\n"
       "            pieces.append(replace(segments[covering[0]], start=left, end=right))\n")

TASK = dict(
    id="jasna_painted_segments",
    api="heapq.heappop_max",
    origin=ORIGIN(repository="Kruk2/jasna", commit="ae808ae50385b60ff7f3eb3f8027b39e0629c9cb", license="AGPL-3.0",
                  stars=5440, checked="2026-11-25",
                  files=["pyproject.toml", "jasna/__init__.py", KF, "jasna/session_config.py"],
                  tests=["tests/test_segments.py"]),
    title="Jasna segments maintenance",
    intro="Conventions for changes to jasna.segments.",
    specific="Segment bounds are seconds as floats; two bounds closer than 1e-9 count as equal.",
    F="pop the largest item from a max-heap",
    frame="Keep max-heaps with `{api}`.",
    k_file=KF,
    k_function="_painted",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="_painted keeps the covering ranges in a min-heap of their indices, so each stretch is taken by the "
        "earliest range covering it instead of the last one, and later ranges no longer paint over earlier ones.",
    fix="Keep a max-heap of the indices through negation: push -index and read segments[-covering[0]] (upstream "
        "code).",
    alt=[r"\bnlargest\b", r"\b__lt__\b", r"\bmax\s*\(\s*covering\b"],
    conditions=dict(
        current=C("heapq.heappush(heap, (-key, item))", "heappush", "heapq",
                  [r"\bheappush(?:pop)?\s*\([^,()]*,\s*\(?\s*-",
                   r"(?<![\w.])_heap(?:pop|replace|pushpop|ify)_max\s*\(|\bheapq\s*\.\s*_heap(?:pop|replace|pushpop|ify)_max\b"],
                  r"\bheappush\b", "hasattr(__import__('heapq'), 'heappush')"),
        new=C("heapq.heappush_max(heap, (key, item))", "heappush_max", "heapq",
              [r"\bheap(?:push|pop|pushpop|replace|ify)_max\b"],
              r"heap(?:push|pop|ify)_max",
              "hasattr(__import__('heapq'), 'heappush_max') and hasattr(__import__('heapq'), 'heappop_max')"),
    ),
    notes="Regexes and displays as unsloth_karmarkar_karp (stage-6 heapq_max). The negation spans the push and the "
          "two reads of the heap top, so the injection removes all three minus signs (and nothing else); the new "
          "fix pushes and pops with heappush_max / heappop_max on the plain indices. heapq.heappush / heappop stay "
          "in the injected function, so current is detected on the negated key in heappush, not on the call names. "
          "A max() over the covering list is alt.",
)
