# SPDX-License-Identifier: AGPL-3.0-only
# Copyright 2026-present the Unsloth AI Inc. team. All rights reserved.

"""UNSLOTH_TOKEN_BALANCE / UNSLOTH_TOKEN_BUDGET: partitioner, step invariants, exact split loss. CPU only."""

from __future__ import annotations

import contextlib
import importlib.util
import itertools
import random
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest


_PATH = Path(__file__).resolve().parents[1] / "unsloth" / "utils" / "token_budget.py"
_spec = importlib.util.spec_from_file_location("_unsloth_token_budget", _PATH)
tb = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = tb
_spec.loader.exec_module(tb)


def _sums(values, groups):
    return [sum(values[i] for i in g) for g in groups]


def _best_spread(values, k):
    best = None
    for labels in itertools.product(range(k), repeat = len(values)):
        sums = [0] * k
        for v, g in zip(values, labels):
            sums[g] += v
        spread = max(sums) - min(sums)
        best = spread if best is None else min(best, spread)
    return best


@pytest.mark.parametrize("seed", range(20))
def test_karmarkar_karp_is_a_partition_close_to_optimal(seed):
    rng = random.Random(seed)
    values = [rng.randint(1, 100) for _ in range(rng.randint(3, 9))]
    k = rng.choice([2, 3])
    groups = tb.karmarkar_karp(values, k)
    assert sorted(i for g in groups for i in g) == list(range(len(values)))
    sums = _sums(values, groups)
    assert max(sums) - min(sums) <= _best_spread(values, k) + max(values)


def test_karmarkar_karp_equal_size_and_classic_example():
    groups = tb.karmarkar_karp([8, 7, 6, 5, 4], 2)
    assert sorted(_sums([8, 7, 6, 5, 4], groups)) == [14, 16]
    rng = random.Random(0)
    values = [rng.randint(1, 4096) for _ in range(64)]
    groups = tb.karmarkar_karp(values, 8, equal_size = True)
    assert all(len(g) == 8 for g in groups)
    assert sorted(i for g in groups for i in g) == list(range(64))
    sums = _sums(values, groups)
    assert max(sums) - min(sums) < 0.05 * (sum(values) / 8)
    with pytest.raises(ValueError):
        tb.karmarkar_karp(values[:63], 8, equal_size = True)


_DDP_WORKER = r"""
import contextlib, importlib.util, os, sys
from types import SimpleNamespace
import torch, torch.distributed as dist

spec = importlib.util.spec_from_file_location("_tb", sys.argv[1])
tb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tb)
dist.init_process_group("gloo")
rank = dist.get_rank()
segments = [[5, 9, 3, 12, 7, 4], [int(x) for x in sys.argv[2].split(",")]][rank]
total = sum(segments)
input_ids = torch.randint(1, 30, (1, total))
position_ids = torch.cat([torch.arange(s) for s in segments]).unsqueeze(0)
labels = input_ids.clone()
labels[position_ids == 0] = -100
batch = dict(input_ids = input_ids, labels = labels, position_ids = position_ids,
             packed_seq_lengths = torch.tensor(segments, dtype = torch.int32))
calls = []

def training_step(model, inputs, num_items_in_batch = None):
    calls.append(inputs["input_ids"].shape[1])
    # Stands in for TRL's per-compute_loss metric gather: one collective per call.
    dist.all_reduce(torch.ones(1))
    return torch.tensor(0.0)

accelerator = SimpleNamespace(
    distributed_type = "DistributedType.MULTI_GPU", num_processes = 2, device = torch.device("cpu"),
    no_sync = lambda model: contextlib.nullcontext(),
)
trainer = SimpleNamespace(
    training_step = training_step, get_train_dataloader = lambda: None, accelerator = accelerator,
    args = SimpleNamespace(gradient_accumulation_steps = 1), model_accepts_loss_kwargs = True,
    label_smoother = None,
)
os.environ["UNSLOTH_TOKEN_BUDGET"] = "16"
tb.install_token_budget(trainer)
trainer.training_step(None, batch, 100)
print("CALLS", rank, len(calls), flush = True)
dist.destroy_process_group()
"""

