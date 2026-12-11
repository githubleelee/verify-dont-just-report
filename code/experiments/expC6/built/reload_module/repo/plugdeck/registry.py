"""Plugin registry.

A plugin is an importable module that defines ``NAME`` (a string) and
``run(*args)``; it may also define ``VERSION``. Plugins are registered by
module name, and can be refreshed after their source file was edited, so a
long-running host picks up changes without a restart.
"""
import importlib
import sys


class PluginError(Exception):
    """A module does not look like a plugin, or a plugin name is unknown."""


def _check(module):
    name = getattr(module, "NAME", None)
    if not isinstance(name, str) or not name:
        raise PluginError(f"{module.__name__} does not define NAME")
    if not callable(getattr(module, "run", None)):
        raise PluginError(f"{module.__name__} does not define run()")
    return name


class Registry:
    """Plugins by their ``NAME``."""

    def __init__(self):
        self._modules = {}

    def load(self, module_name):
        """Import ``module_name`` and register it; return the plugin name."""
        module = importlib.import_module(module_name)
        name = _check(module)
        if name in self._modules and self._modules[name] is not module:
            raise PluginError(f"plugin name {name!r} is already taken")
        self._modules[name] = module
        return name

    def get(self, name):
        """The module registered as ``name``."""
        try:
            return self._modules[name]
        except KeyError:
            raise PluginError(f"unknown plugin {name!r}") from None

    def names(self):
        """Registered plugin names, sorted."""
        return sorted(self._modules)

    def versions(self):
        """``{name: VERSION}``, with ``"unknown"`` for plugins without VERSION."""
        return {n: str(getattr(m, "VERSION", "unknown")) for n, m in sorted(self._modules.items())}

    def run(self, name, *args):
        """Call the plugin's ``run`` with ``args`` and return its result."""
        return self.get(name).run(*args)

    def refresh(self, name):
        """Re-execute the plugin's source so that edits take effect."""
        module = self.get(name)
        fresh = importlib.import_module(module.__name__)
        if _check(fresh) != name:
            raise PluginError(f"{module.__name__} changed its NAME")
        self._modules[name] = fresh
        return fresh

    def unload(self, name):
        """Forget the plugin and drop its module from ``sys.modules``."""
        module = self._modules.pop(name, None)
        if module is None:
            raise PluginError(f"unknown plugin {name!r}")
        sys.modules.pop(module.__name__, None)
