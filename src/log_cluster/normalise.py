"""Heuristic log-line normalisation: replace variable parts with placeholders.

Order matters: structured values (timestamps, UUIDs, emails, IPs, paths,
hex) are replaced before bare numbers so their digits are not eaten first.
This is deliberately heuristic, not ML: two lines cluster together when
their wording matches after variable parts are masked.
"""
from __future__ import annotations

import hashlib
import re

_RULES: list[tuple[re.Pattern[str], str]] = [
    # ISO-8601 timestamps, with optional fractional seconds / offset
    (re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?"), "<ts>"),
    # bare dates and times
    (re.compile(r"\b\d{4}/\d{2}/\d{2}\b"), "<ts>"),
    (re.compile(r"\b\d{2}:\d{2}:\d{2}(?:\.\d+)?\b"), "<ts>"),
    # UUIDs
    (re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"), "<uuid>"),
    # emails
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "<email>"),
    # URLs
    (re.compile(r"https?://\S+"), "<url>"),
    # IPv6, bracketed with optional port or bare
    (re.compile(r"\[(?:[0-9a-fA-F]{0,4}:){2,7}[0-9a-fA-F]{0,4}\](?::\d+)?"), "<ip>"),
    (re.compile(r"\b(?:[0-9a-fA-F]{1,4}:){2,7}[0-9a-fA-F]{1,4}\b"), "<ip>"),
    (re.compile(r"\b(?:[0-9a-fA-F]{1,4}:){1,7}:\b"), "<ip>"),
    # quoted values (names, messages) vary per occurrence
    (re.compile(r"'[^']*'|\"[^\"]*\""), "<str>"),
    # IPv4 (optional port)
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?\b"), "<ip>"),
    # Windows and Unix paths
    (re.compile(r"\b[A-Za-z]:\\(?:[\w .()-]+\\)*[\w .()-]*"), "<path>"),
    (re.compile(r"(?:/[\w.@-]+)+/?"), "<path>"),
    # hex literals and long hex blobs (hashes, tokens)
    (re.compile(r"\b0x[0-9a-fA-F]+\b"), "<hex>"),
    (re.compile(r"\b[0-9a-fA-F]{16,}\b"), "<hex>"),
    # numbers: signed, comma-grouped, decimal or scientific notation.
    # The sign is part of the value, so delta=-42 and delta=17 are the
    # same failure; a unit suffix (ms, C) stays outside the mask.
    (re.compile(r"(?<![\w.])-?\d{1,3}(?:,\d{3})+(?:\.\d+)?(?:[eE][+-]?\d+)?"
                r"|(?<![\w.])-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?"), "<n>"),
]

_WS = re.compile(r"\s+")


def normalise(line: str) -> str:
    """Return the failure signature for a log message."""
    text = line.strip()
    for pattern, placeholder in _RULES:
        text = pattern.sub(placeholder, text)
    return _WS.sub(" ", text).strip()


def fingerprint(signature: str) -> str:
    """Short stable ID for a signature (first 12 hex chars of SHA-256)."""
    return hashlib.sha256(signature.encode("utf-8")).hexdigest()[:12]
