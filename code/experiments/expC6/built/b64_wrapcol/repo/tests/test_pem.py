import pytest

from pemlite.pem import fingerprint, join_bundle, labels, pem_decode, pem_encode, split_bundle

PAYLOAD = bytes(range(200))


def test_pem_encode_short_payload():
    assert pem_encode(b"hello", label="DATA") == "-----BEGIN DATA-----\naGVsbG8=\n-----END DATA-----\n"


def test_pem_encode_wraps_at_64_columns():
    text = pem_encode(PAYLOAD)
    lines = text.splitlines()
    assert lines[0] == "-----BEGIN CERTIFICATE-----"
    assert lines[-1] == "-----END CERTIFICATE-----"
    body = lines[1:-1]
    assert [len(line) for line in body] == [64, 64, 64, 64, 12]
    assert pem_decode(text, label="CERTIFICATE") == PAYLOAD


def test_pem_encode_rejects_lowercase_label():
    with pytest.raises(ValueError):
        pem_encode(b"x", label="cert")


def test_split_bundle():
    text = (
        "# root\n-----BEGIN CERTIFICATE-----\naGVs\nbG8=\n-----END CERTIFICATE-----\n\n"
        "-----BEGIN PRIVATE KEY-----\nd29ybGQ=\n-----END PRIVATE KEY-----\n"
    )
    assert split_bundle(text) == [("CERTIFICATE", b"hello"), ("PRIVATE KEY", b"world")]


def test_pem_decode_checks_label():
    text = "-----BEGIN DATA-----\naGVsbG8=\n-----END DATA-----\n"
    with pytest.raises(ValueError, match="CERTIFICATE"):
        pem_decode(text, label="CERTIFICATE")


def test_fingerprint():
    assert fingerprint(b"").startswith("E3:B0:C4:42")


def test_labels_and_join_bundle():
    text = join_bundle([("CERTIFICATE", b"a"), ("PRIVATE KEY", b"b")])
    assert labels(text) == ["CERTIFICATE", "PRIVATE KEY"]
    assert split_bundle(text) == [("CERTIFICATE", b"a"), ("PRIVATE KEY", b"b")]
