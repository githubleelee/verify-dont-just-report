"""Round-8 sandbox selection (SPEC_EXPC8 section 3): the round-6/7 rules (experiments/expC6/sandbox6: image
aplab-sandbox:py315, --network none, read-only root and read-only /work mount, 1 GB memory, 1 CPU, 256 pids, no
capabilities, non-root user) with container names prefixed "aplab-c8-". Importing this module switches the image of
experiments.expC4.sandbox in THIS process only (as sandbox6 does); every expC8 entry point imports it first.
"""
from experiments.expC6 import sandbox6  # noqa: F401  (selects aplab-sandbox:py315 and checks docker)
from experiments.expC4 import sandbox

IMAGE8 = sandbox6.IMAGE6
sandbox.NAME_PREFIX = "aplab-c8-"
assert sandbox.IMAGE == IMAGE8
