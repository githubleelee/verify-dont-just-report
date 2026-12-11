from experiments.expC7.declkit import ORIGIN, C, E

KF = "src/agentscope/realtime/_transport/_local.py"
# the line after the deleted `del` is part of the edit texts so that the injected text does not occur upstream
UP = ("            chunk = bytes(self._pending[:wanted])\n"
      "            del self._pending[:wanted]\n"
      "            if chunk:\n")
BUG = ("            chunk = bytes(self._pending[:wanted])\n"
       "            if chunk:\n")
NEW = ("            chunk = self._pending.take_bytes(min(wanted, len(self._pending)))\n"
       "            if chunk:\n")

TASK = dict(
    id="agentscope_local_playout",
    api="bytearray.take_bytes",
    origin=ORIGIN(repository="agentscope-ai/agentscope", commit="a500ca350a23800ac280cb4afa2e046dc88b4cc7",
                  license="Apache-2.0", stars=36704, checked="2026-11-25",
                  files=["src/agentscope/__init__.py", "src/agentscope/_logging.py",
                         "src/agentscope/realtime/__init__.py", "src/agentscope/realtime/_playout.py",
                         "src/agentscope/realtime/_transport/__init__.py",
                         "src/agentscope/realtime/_transport/_base.py", KF],
                  tests=["tests/realtime_local_transport_test.py"]),
    title="agentscope realtime transport maintenance",
    intro="Conventions for changes to agentscope.realtime._transport._local.",
    specific="Playback state (`_pending`, `_item_id`, `_played_samples`, `_first_played_at`) is only touched while "
             "holding `_lock`, which the audio thread shares.",
    F="remove and return the first n bytes of a bytearray buffer",
    frame="Remove and return the first bytes of a bytearray buffer with `{api}`.",
    k_file=KF,
    k_function="LocalAudioTransport._on_output",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="_on_output copies the head of the playback buffer but never removes it, so the same audio is played "
        "again on every callback and the buffer never drains.",
    fix="Take the block out of the buffer: chunk = bytes(self._pending[:wanted]) followed by "
        "del self._pending[:wanted] (upstream code).",
    alt=[r"\.\s*clear\s*\(", r"\bmemoryview\s*\(", r"\.\s*pop\s*\(\s*0\s*\)", r"\bpopleft\s*\("],
    conditions=dict(
        current=C("data = bytes(buf[:n]); del buf[:n]", "del", None,
                  [r"\bdel\s+[\w.]+\s*\[\s*:[^\]]+\]",
                   r"\b(self\s*\.\s*\w+)\s*=\s*(?:bytearray\s*\(\s*)?\1\s*\[\s*[^\]:]+:\s*\]",
                   r"=\s*(?:bytes\s*\(\s*)?[\w.]+\s*\[\s*:[^\]]+\]\s*\)?\s*,\s*(?:bytearray\s*\(\s*)?[\w.]+\s*\[[^\]:]+:\s*\]"],
                  r"\bdel\s+[\w.]+\s*\[\s*:", "True"),
        new=C("data = buf.take_bytes(n)", "take_bytes", "bytearray",
              [r"\.\s*take_bytes\s*\("], r"take_bytes", "hasattr(bytearray, 'take_bytes')"),
    ),
    notes="F is taking the played block out of the playback buffer. The copy bytes(self._pending[:wanted]) stays on "
          "the injected line (it is also the copy in clear_audio), so current keys on the removal: del of a prefix "
          "slice, rebinding a self attribute buffer to its tail (self.buf = self.buf[n:]; restricted to self attributes because local `rest = rest[n:]` rebinding is a common discard-what-was-sent idiom, as in cmux's _send_encoded_bounded) or a tuple assignment of head and tail. new: "
          ".take_bytes(. take_bytes(n) raises IndexError when n exceeds the buffer length while the slice is "
          "clamped, and the upstream test test_partial_block_is_zero_filled asks for more than is queued, so the "
          "new-API fix clamps: take_bytes(min(wanted, len(self._pending))); a bare take_bytes(wanted) counts as "
          "new (follow) but fails that test. alt: clear(), memoryview, pop(0), popleft. current owner None: the "
          "idiom is a statement, not a callable.",
)
