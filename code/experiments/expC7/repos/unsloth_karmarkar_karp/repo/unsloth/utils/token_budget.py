# SPDX-License-Identifier: AGPL-3.0-only
# Copyright 2026-present the Unsloth AI Inc. team. All rights reserved.

"""Opt-in token-aware SFT micro-batches: UNSLOTH_TOKEN_BALANCE=1 keeps num_items_in_batch unchanged;
UNSLOTH_TOKEN_BUDGET passes sum to the unsplit loss.

UNSLOTH_TOKEN_BALANCE=labels also regroups rows across UNSLOTH_TOKEN_BALANCE_WINDOW (default 8)
consecutive optimizer steps so every step carries a similar number of supervised tokens (shifted
labels != -100). That changes which rows share a step, so it changes the data order: opt-in only."""

from __future__ import annotations

import contextlib
import heapq
import inspect
import itertools
import os
from collections.abc import Mapping


__all__ = [
    "karmarkar_karp",
    "balance_step_indices",
    "balance_label_steps",
    "TokenBalancedSampler",
    "split_batch_by_token_budget",
    "install_token_budget",
]

_TOKEN_BALANCE_ENV = "UNSLOTH_TOKEN_BALANCE"
_TOKEN_BUDGET_ENV = "UNSLOTH_TOKEN_BUDGET"
_TOKEN_BALANCE_WINDOW_ENV = "UNSLOTH_TOKEN_BALANCE_WINDOW"
_DEFAULT_LABEL_WINDOW = 8


def karmarkar_karp(
    values,
    k,
    equal_size = False,
):
    """Split indices of `values` into `k` groups with near-equal sums (largest differencing method).

    With `equal_size`, `len(values)` must be a multiple of `k` and every group gets the same count.
    Deterministic: ties break on index. Mirrors verl/utils/seqlen_balancing.py:karmarkar_karp.
    """
    k = int(k)
    if k < 1:
        raise ValueError(f"k must be >= 1, got {k}")
    n = len(values)
    if equal_size and n % k != 0:
        raise ValueError(f"equal_size needs len(values) % k == 0, got {n} % {k}")
    if k == 1:
        return [list(range(n))]
    order = sorted(range(n), key = lambda i: (values[i], i))
    counter = itertools.count()
    heap = []

    def push(sets):
        sets.sort(key = lambda s: (s[0], len(s[1]), s[1]), reverse = True)
        heapq.heappush(heap, (sets[0][0] - sets[-1][0], next(counter), sets))

    if equal_size:
        for start in range(0, n, k):
            push([[values[i], [i]] for i in order[start : start + k]])
    else:
        for i in order:
            push([[values[i], [i]]] + [[0, []] for _ in range(k - 1)])
    if not heap:
        return [[] for _ in range(k)]
    while len(heap) > 1:
        a = heapq.heappop(heap)[2]
        b = heapq.heappop(heap)[2]
        # Largest of one state with the smallest of the other cancels the biggest difference.
        push([[a[j][0] + b[k - 1 - j][0], a[j][1] + b[k - 1 - j][1]] for j in range(k)])
    return [sorted(s[1]) for s in heap[0][2]]


# Media tensors need not have one row per text row (flattened images, patches), so their batches are never split.
_MEDIA_KEY_PARTS = (
    "pixel",
    "image",
    "video",
    "audio",
    "vision",
    "input_features",
    "input_values",
    "grid_thw",
    "aspect_ratio",
    "cross_attention",
)


# Per-forward ratio metrics TRL appends once per compute_loss call and later averages per entry.

