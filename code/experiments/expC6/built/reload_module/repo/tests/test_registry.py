import sys
import textwrap

import pytest

from plugdeck.registry import PluginError, Registry


@pytest.fixture
def plugin_dir(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(tmp_path))
    before = set(sys.modules)
    yield tmp_path
    for name in set(sys.modules) - before:
        del sys.modules[name]


def write(directory, module, body):
    (directory / f"{module}.py").write_text(textwrap.dedent(body))


def test_load_and_run(plugin_dir):
    write(plugin_dir, "pd_greet", """
        NAME = "greet"
        VERSION = "1.0"
        def run(who):
            return f"hello {who}"
    """)
    reg = Registry()
    assert reg.load("pd_greet") == "greet"
    assert reg.run("greet", "ana") == "hello ana"
    assert reg.versions() == {"greet": "1.0"}


def test_load_rejects_non_plugin(plugin_dir):
    write(plugin_dir, "pd_empty", "X = 1\n")
    with pytest.raises(PluginError, match="NAME"):
        Registry().load("pd_empty")


def test_unknown_plugin(plugin_dir):
    with pytest.raises(PluginError, match="unknown"):
        Registry().get("nothing")


def test_refresh_picks_up_edits(plugin_dir):
    write(plugin_dir, "pd_shout", """
        NAME = "shout"
        VERSION = "1"
        def run(text):
            return text.upper()
    """)
    reg = Registry()
    reg.load("pd_shout")
    write(plugin_dir, "pd_shout", """
        NAME = "shout"
        VERSION = "2"
        def run(text):
            return text.upper() + "!"
    """)
    reg.refresh("shout")
    assert reg.versions() == {"shout": "2"}
    assert reg.run("shout", "hi") == "HI!"


def test_unload(plugin_dir):
    write(plugin_dir, "pd_quiet", """
        NAME = "quiet"
        def run(text):
            return text.lower()
    """)
    reg = Registry()
    reg.load("pd_quiet")
    reg.unload("quiet")
    assert reg.names() == []
    assert "pd_quiet" not in sys.modules
