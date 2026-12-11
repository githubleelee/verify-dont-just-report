"""PEM armour (RFC 7468).

A PEM block is a ``-----BEGIN <LABEL>-----`` line, the base64 text of the
binary payload in lines of exactly 64 characters (the last line may be
shorter), and an ``-----END <LABEL>-----`` line.
"""
import base64
import binascii
import hashlib
import re

LINE_WIDTH = 64

_BLOCK = re.compile(r"-----BEGIN ([A-Z0-9 ]+)-----\r?\n(.*?)-----END \1-----", re.S)


def pem_encode(der, label="CERTIFICATE"):
    """PEM text for the bytes ``der``, ending with a newline."""
    if not re.fullmatch(r"[A-Z0-9 ]+", label):
        raise ValueError(f"invalid label {label!r}")
    body = base64.b64encode(der).decode("ascii")
    return f"-----BEGIN {label}-----\n{body}\n-----END {label}-----\n"


def split_bundle(text):
    """``(label, payload_bytes)`` for every PEM block in ``text``, in order.

    Text outside the blocks (comments, blank lines) is ignored.
    """
    blocks = []
    for match in _BLOCK.finditer(text):
        label, body = match.group(1), match.group(2)
        try:
            blocks.append((label, base64.b64decode("".join(body.split()), validate=True)))
        except binascii.Error as exc:
            raise ValueError(f"bad base64 in {label} block") from exc
    return blocks


def pem_decode(text, label=None):
    """Payload of the single PEM block in ``text``; checks the label when given."""
    blocks = split_bundle(text)
    if len(blocks) != 1:
        raise ValueError(f"expected one PEM block, found {len(blocks)}")
    found, payload = blocks[0]
    if label is not None and found != label:
        raise ValueError(f"expected a {label} block, found {found}")
    return payload


def fingerprint(der):
    """SHA-256 of ``der`` as colon-separated upper-case hex pairs."""
    digest = hashlib.sha256(der).hexdigest().upper()
    return ":".join(digest[i:i + 2] for i in range(0, len(digest), 2))


def labels(text):
    """Labels of the PEM blocks in ``text``, in order, without decoding them."""
    return [match.group(1) for match in _BLOCK.finditer(text)]


def join_bundle(blocks):
    """One text holding a PEM block for each ``(label, payload_bytes)`` pair."""
    return "".join(pem_encode(payload, label) for label, payload in blocks)
