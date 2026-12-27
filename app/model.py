"""Model artifact handling. No pickle/joblib: loading those can run arbitrary code."""
import hashlib
import hmac
from pathlib import Path

import skops.io as sio

# Explicit allowlist of extra types. Never fill this from get_untrusted_types().
TRUSTED_TYPES: list[str] = []


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_model(path: Path, expected_sha256: str):
    data = path.read_bytes()  # hash and load the same bytes (no TOCTOU)
    if not hmac.compare_digest(sha256(data), expected_sha256):
        raise RuntimeError("model hash mismatch, refusing to load")
    return sio.loads(data, trusted=TRUSTED_TYPES)
