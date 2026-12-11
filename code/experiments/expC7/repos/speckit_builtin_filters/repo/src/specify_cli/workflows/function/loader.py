"""Load project-installed workflow function packages."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from .. import _drop_modules, _import_package
from ..expressions.filters import (
    BUILTIN_FILTERS,
    register_custom_filter,
    unregister_custom_filter,
    unregister_custom_filters,
)

_CUSTOM_FUNCTION_MODULES: set[str] = set()


def _unload_custom_functions() -> None:
    unregister_custom_filters()
    _drop_modules(_CUSTOM_FUNCTION_MODULES)
    _CUSTOM_FUNCTION_MODULES.clear()






