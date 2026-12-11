from __future__ import annotations


class TestBytesArguments:
    def test_shquote_bytes(self):
        from plumbum.commands import shquote

        assert shquote(b"test") == "test"
        assert shquote(b"a b") == "'a b'"
