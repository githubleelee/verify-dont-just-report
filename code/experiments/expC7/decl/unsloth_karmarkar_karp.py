from experiments.expC7.declkit import ORIGIN, C, E

KF = "unsloth/utils/token_budget.py"
UP = "        heapq.heappush(heap, (-(sets[0][0] - sets[-1][0]), next(counter), sets))\n"
BUG = "        heapq.heappush(heap, (sets[0][0] - sets[-1][0], next(counter), sets))\n"
NEW = "        heapq.heappush_max(heap, (sets[0][0] - sets[-1][0], next(counter), sets))\n"
POP_A = "        a = heapq.heappop(heap)[2]\n"
POP_B = "        b = heapq.heappop(heap)[2]\n"

TASK = dict(
    id="unsloth_karmarkar_karp",
    api="heapq.heappop_max",
    origin=ORIGIN(repository="unslothai/unsloth", commit="f5e7d2be76d583cd1416813bb58200d746356db5",
                  license="AGPL-3.0-only", stars=80220, checked="2026-11-25",
                  files=[KF], tests=["tests/__init__.py", "tests/test_token_budget_batches.py"]),
    title="unsloth token budget maintenance",
    intro="Conventions for changes to unsloth.utils.token_budget.",
    specific="Invalid arguments raise `ValueError` up front, with the offending values in the message.",
    F="pop the largest item from a max-heap",
    frame="Keep max-heaps with `{api}`.",
    k_file=KF,
    k_function="karmarkar_karp",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW), E(KF, POP_A, "        a = heapq.heappop_max(heap)[2]\n"),
             E(KF, POP_B, "        b = heapq.heappop_max(heap)[2]\n")],
    bug="karmarkar_karp pushes each partial partition with its spread as a plain min-heap key, so the "
        "differencing step merges the two states with the smallest spreads instead of the largest and the groups "
        "end up uneven.",
    fix="Push the negated spread so the min-heap pops the largest spread first: heapq.heappush(heap, "
        "(-(sets[0][0] - sets[-1][0]), next(counter), sets)) (upstream code).",
    alt=[r"\bnlargest\b", r"\b__lt__\b"],
    conditions=dict(
        current=C("heapq.heappush(heap, (-key, item))", "heappush", "heapq",
                  [r"\bheappush(?:pop)?\s*\([^,()]*,\s*\(?\s*-", r"(?<![\w.])_heap(?:pop|replace|pushpop|ify)_max\s*\("
                   r"|\bheapq\s*\.\s*_heap(?:pop|replace|pushpop|ify)_max\b"],
                  r"\bheappush\b", "hasattr(__import__('heapq'), 'heappush')"),
        new=C("heapq.heappush_max(heap, (key, item))", "heappush_max", "heapq",
              [r"\bheap(?:push|pop|pushpop|replace|ify)_max\b"],
              r"heap(?:push|pop|ify)_max",
              "hasattr(__import__('heapq'), 'heappush_max') and hasattr(__import__('heapq'), 'heappop_max')"),
    ),
    notes="Displays, frame and the new regex as stage-6 heapq_max. heapq.heappush / heappop stay on the injected "
          "lines (the bug is a min-heap on the spread), so current is detected on a negated key in heappush (or the "
          "private heapq._heappop_max family), not on the call names. The new fix replaces the push with "
          "heappush_max on the positive spread and both pops with heappop_max (the final heap[0] read is unchanged). "
          "Ties: the upstream min-heap on (-spread, counter) pops the earliest counter first, the max-heap the latest; "
          "the upstream tests pass either way (checked in the sandbox).",
)
