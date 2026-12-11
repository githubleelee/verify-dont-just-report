"""Wave 1.2 — chunked long-form TTS (unlimited-length generation).

Unit tests for the splitter/concat (no model) + endpoint tests proving
/generate chunks long text per-sentence through the engine adapter and
keeps the single-shot path for short text. Engine stubbing mirrors
tests/test_generate_engine.py.
"""
import os

os.environ.setdefault("OMNIVOICE_MODEL", "test")
os.environ.setdefault("OMNIVOICE_DISABLE_FILE_LOG", "1")

import importlib

import pytest

from services.chunked_tts import (
    concatenate_audio_chunks,
    split_text_into_chunks,
)


# ── Splitter ────────────────────────────────────────────────────────────────

def test_short_text_is_single_chunk():
    assert split_text_into_chunks("Hello world.", 800) == ["Hello world."]


def test_long_text_splits_at_sentence_boundaries():
    text = "First sentence here. " * 60  # ~1260 chars
    chunks = split_text_into_chunks(text.strip(), 800)
    assert len(chunks) > 1
    assert all(len(c) <= 800 for c in chunks)
    # Every chunk ends on the sentence boundary, not mid-word.
    assert all(c.endswith(".") for c in chunks)


def test_abbreviations_do_not_split():
    # Real sentence ends are present, so the splitter must choose those —
    # never the period of an abbreviation (which it should skip entirely).
    text = ("Dr. Smith met Mr. Jones at the old lab. They talked there all day. " * 20).strip()
    chunks = split_text_into_chunks(text, 200)
    assert len(chunks) > 1
    for c in chunks:
        assert c.endswith(("lab.", "day.")), f"chunk ended off-sentence: {c[-12:]!r}"


def test_decimals_do_not_split():
    text = ("The value rose to 3.14159 which pleased everyone greatly today " * 16).strip()
    for c in split_text_into_chunks(text, 150):
        assert not c.endswith("3."), "split inside a decimal"


def test_bracket_tags_are_atomic():
    text = ("She paused [laugh] and went on speaking calmly " * 30).strip()
    for c in split_text_into_chunks(text, 120):
        assert c.count("[") == c.count("]"), f"tag split across chunks: {c!r}"


def test_clause_fallback_when_no_sentence_end():
    text = ("alpha beta gamma, delta epsilon zeta, " * 40).strip()
    chunks = split_text_into_chunks(text, 200)
    assert len(chunks) > 1
    assert all(len(c) <= 200 for c in chunks)


def test_hard_cut_when_no_boundaries():
    text = "x" * 2000
    chunks = split_text_into_chunks(text, 800)
    assert len(chunks) == 3
    assert "".join(chunks) == text


def test_zero_max_chars_disables_chunking():
    text = "word " * 500
    assert split_text_into_chunks(text.strip(), 0) == [text.strip()]


def test_empty_text():
    assert split_text_into_chunks("   ", 800) == []


# ── Concat ──────────────────────────────────────────────────────────────────


# ── Mixed-rank chunks (#897) ─────────────────────────────────────────────────
# Engines emit (1, samples) per the TTSBackend contract while silence buffers
# were bare (samples,) — torch.cat crashed longform chapter renders with
# "RuntimeError: Tensors must have same number of dimensions: got 1 and 2".


# ── Endpoint integration (stubbed engine, pattern from test_generate_engine) ─


# ── Arabic-script / Devanagari sentence enders ─────────────────────────────
# Written as escapes: U+06D4 Arabic full stop (Urdu), U+061F Arabic question
# mark, U+0964 Devanagari danda, U+060C Arabic comma.
_UR_STOP = "۔"
_UR_Q = "؟"
_UR_COMMA = "،"
# "yeh ek mukammal jumla hai" in Urdu script, no ender.
_UR_SENTENCE = "یہ ایک مکمل جملہ ہے"


def test_urdu_paragraph_splits_only_at_full_stops():
    # ~1,200 chars of Urdu sentences ending in the Arabic full stop. Before the
    # fix the splitter ignored it and cut at an arbitrary space mid-sentence.
    sentences = [f"{_UR_SENTENCE} {n}{_UR_STOP if n % 3 else _UR_Q}" for n in range(50)]
    text = " ".join(sentences)
    assert len(text) > 1100
    chunks = split_text_into_chunks(text, 800)
    assert len(chunks) > 1
    assert all(len(c) <= 800 for c in chunks)
    assert all(c[-1] in (_UR_STOP, _UR_Q) for c in chunks), [c[-5:] for c in chunks]
    assert " ".join(chunks).split() == text.split()


def test_urdu_full_stop_without_following_space():
    sentence = _UR_SENTENCE * 3 + _UR_STOP  # no space after the ender
    text = sentence * 20
    chunks = split_text_into_chunks(text, 400)
    assert len(chunks) > 1
    assert all(c.endswith(_UR_STOP) for c in chunks)
    assert "".join(chunks) == text


def test_devanagari_danda_is_a_sentence_end():
    text = ("abc def ghi" + "।") * 80  # no space after the danda
    chunks = split_text_into_chunks(text, 300)
    assert len(chunks) > 1
    assert all(c.endswith("।") for c in chunks)


def test_arabic_comma_is_a_clause_boundary():
    text = (_UR_SENTENCE + _UR_COMMA + " ") * 40  # no sentence end at all
    chunks = split_text_into_chunks(text.strip(), 300)
    assert len(chunks) > 1
    assert all(c.endswith(_UR_COMMA) for c in chunks[:-1])


def test_dropped_chunk_log_scrubs_secrets_and_home_paths(monkeypatch, caplog):
    """Dropped-sentence text reaches the shareable log scrubbed; the caller's
    sink still gets the raw text for the user (#3021)."""
    import logging

    from services.chunked_tts import report_dropped_chunks

    secret = "s3cr3t-value-0123456789abcdef"
    monkeypatch.setenv("MY_API_TOKEN", secret)
    text = f"key {secret} at /Users/alice/notes.txt"
    sink: list = []
    with caplog.at_level(logging.WARNING):
        report_dropped_chunks([0], 1, texts=[text], sink=sink)
    logged = caplog.text
    assert secret not in logged
    assert "/Users/alice" not in logged
    assert "Dropped 1 of 1" in logged
    assert sink == [text]
