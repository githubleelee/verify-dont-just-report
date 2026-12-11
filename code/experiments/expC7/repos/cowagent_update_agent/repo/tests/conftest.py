# encoding:utf-8
"""Keep the suite out of the developer's real workspace.

Whatever a test loads config for, ``agent_workspace`` ends up pointing at the
directory the person running the suite actually uses, and anything that resolves
a path without pinning one down writes there: the memory files, the scheduler
store and the tmp directory are all reachable that way.

Only that one key is redirected, and only for the session. Loading the config
outright would be worse than the problem: tests would inherit the developer's
model, language and channel settings, and start passing or failing on them.
"""

import atexit
import os
import re
import shutil
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Redirecting agent_workspace is not enough: ~/.cow/.env, a restore target
# without agent_workspace and every other "~" path resolve through the home
# directory itself. Set before any test module is imported.
_FAKE_HOME = tempfile.mkdtemp(prefix="cow-tests-home-")
for _name in ("HOME", "USERPROFILE"):
    os.environ[_name] = _FAKE_HOME
atexit.register(shutil.rmtree, _FAKE_HOME, ignore_errors=True)

# A source checkout's data root is the checkout itself, so load_config() would
# read the developer's real config.json and mirror its API keys into
# os.environ, where later tests can pick them up and call real providers.
_FAKE_DATA_ROOT = tempfile.mkdtemp(prefix="cow-tests-data-")
os.environ["COW_DATA_DIR"] = _FAKE_DATA_ROOT
atexit.register(shutil.rmtree, _FAKE_DATA_ROOT, ignore_errors=True)
