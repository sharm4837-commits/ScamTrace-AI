import hashlib
import os
import re

# College-project note: a fixed/default salt lets someone precompute hashes for
# all 10-digit phone numbers and reverse a match. For anything beyond a demo,
# set SCAMTRACE_HASH_SALT to a long random value kept out of source control
# (e.g. an environment variable), never commit a real salt to GitHub.
SALT = os.environ.get("SCAMTRACE_HASH_SALT", "scamtrace-demo-salt-change-me")

_SPLIT = re.compile(r"[,/;|]+|\s{2,}")


def _normalize_token(tok):
    t = tok.strip().lower()
    digits = re.sub(r"\D", "", t)
    if len(digits) >= 8:
        return digits[-10:]  # treat as a phone number, last 10 digits
    return t


def tokens_of(raw):
    """A seller-contact field may hold more than one identifier
    ('98xxxxxx10 / seller@upi'); split it so each is matched on its own."""
    if not raw:
        return []
    parts = [p for p in _SPLIT.split(raw) if p.strip()]
    return sorted({_normalize_token(p) for p in parts if _normalize_token(p)})


def hash_token(kind, token):
    if not token:
        return None
    return hashlib.sha256((SALT + ":" + kind + ":" + token).encode("utf-8")).hexdigest()


def hash_identifier(kind, value):
    """Single-identifier case (e.g. a website domain): no splitting needed."""
    v = (value or "").strip().lower()
    if kind == "domain":
        v = v.removeprefix("www.")
    return hash_token(kind, v) if v else None
