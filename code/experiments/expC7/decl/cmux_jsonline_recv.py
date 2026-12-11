from experiments.expC7.declkit import ORIGIN, C, E

KF = "cmux/transport.py"
# the `break` after the deleted `del` is part of the edit texts so that the injected text does not occur upstream
UP = ("                        raw = bytes(self._buffer[:newline])\n"
      "                        del self._buffer[: newline + 1]\n"
      "                        break\n")
BUG = ("                        raw = bytes(self._buffer[:newline])\n"
       "                        break\n")
NEW = ("                        raw = self._buffer.take_bytes(newline + 1)[:-1]\n"
       "                        break\n")

TASK = dict(
    id="cmux_jsonline_recv",
    api="bytearray.take_bytes",
    origin=ORIGIN(repository="manaflow-ai/cmux", commit="9cd99ccb2cdc3674572d89e5a154369d7801d283",
                  license="GPL-3.0-or-later", stars=28958, checked="2026-11-25",
                  files=["cmux-tui/bindings/python/cmux/ (every file)"],
                  tests=["cmux-tui/bindings/python/tests/ (every file except test_package_consumer.py and test_resource_api.py)"]),
    title="cmux transport maintenance",
    intro="Conventions for changes to cmux.transport.",
    specific="Frames are single JSON lines; a frame longer than `max_line_bytes` closes the connection and raises "
             "`ProtocolError`.",
    F="remove and return the first n bytes of a bytearray buffer",
    frame="Remove and return the first bytes of a bytearray buffer with `{api}`.",
    k_file=KF,
    k_function="JsonLineConnection._recv",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="JsonLineConnection._recv copies the next JSON line out of the receive buffer but never removes it, so "
        "every later recv returns the same frame again.",
    fix="Take the line and its newline out of the buffer: raw = bytes(self._buffer[:newline]) followed by "
        "del self._buffer[: newline + 1] (upstream code).",
    alt=[r"\.\s*clear\s*\(", r"\bmemoryview\s*\(", r"\.\s*pop\s*\(\s*0\s*\)", r"\.\s*partition\s*\(\s*b"],
    conditions=dict(
        current=C("data = bytes(buf[:n]); del buf[:n]", "del", None,
                  [r"\bdel\s+[\w.]+\s*\[\s*:[^\]]+\]",
                   r"\b(self\s*\.\s*\w+)\s*=\s*(?:bytearray\s*\(\s*)?\1\s*\[\s*[^\]:]+:\s*\]",
                   r"=\s*(?:bytes\s*\(\s*)?[\w.]+\s*\[\s*:[^\]]+\]\s*\)?\s*,\s*(?:bytearray\s*\(\s*)?[\w.]+\s*\[[^\]:]+:\s*\]"],
                  r"\bdel\s+[\w.]+\s*\[\s*:", "True"),
        new=C("data = buf.take_bytes(n)", "take_bytes", "bytearray",
              [r"\.\s*take_bytes\s*\("], r"take_bytes", "hasattr(bytearray, 'take_bytes')"),
    ),
    notes="F is taking one JSON line (and its newline) out of the receive buffer. The copy "
          "bytes(self._buffer[:newline]) stays on the injected line, so current keys on the removal: del of a "
          "prefix slice, rebinding a self attribute buffer to its tail (self.buf = self.buf[n:]; restricted to self attributes because local `rest = rest[n:]` rebinding is a common discard-what-was-sent idiom, as in cmux's _send_encoded_bounded) or a tuple assignment of head and tail "
          "(same regexes as agentscope_local_playout). new: .take_bytes(; the new-API fix takes newline + 1 bytes "
          "and drops the newline. buffer.partition(b...) splitting is alt. The mini-repository moves "
          "cmux-tui/bindings/python/ to its root. Licence: the repository LICENSE puts this material under "
          "GPL-3.0-or-later (the package metadata says MIT; some server directories, not used here, are BUSL-1.1).",
)
