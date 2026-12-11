"""Round-6 sandbox selection (SPEC_EXPC6 section 2): the stage-4 sandbox rules with image aplab-sandbox:py315
(CPython 3.15.2 + pinned wheels, experiments/sandbox/py315/). Importing this module switches the image used by
experiments.expC4.sandbox in THIS process (its docker_cmd reads the module globals at call time). Every expC6
entry point imports it before running anything; stage-4/5 processes are unaffected.
"""
from experiments.expC4 import sandbox

IMAGE6 = "aplab-sandbox:py315"
sandbox.IMAGE = IMAGE6
sandbox.NAME_PREFIX = "aplab-c6-"
assert sandbox.docker_available(), f"docker image {IMAGE6} missing or docker not running"
