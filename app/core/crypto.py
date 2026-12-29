"""Ed25519 signing/verification and SHA-256 hash-chain helpers (Harmonized C1)."""

from __future__ import annotations

import base64
import hashlib
import json
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)


def canonical_json_bytes(data: dict[str, Any]) -> bytes:
    """Serialize a dict deterministically for hashing and signatures."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")


def compute_audit_hash(prev_hash: str, record: dict[str, Any]) -> str:
    """Compute SHA-256 record hash linking `prev_hash` to `record`."""
    h = hashlib.sha256()
    h.update(prev_hash.encode("ascii"))
    h.update(b"|")
    h.update(canonical_json_bytes(record))
    return h.hexdigest()


def generate_ed25519_keypair() -> tuple[Ed25519PrivateKey, Ed25519PublicKey]:
    """Generate a fresh Ed25519 keypair (Zone 3 private / Zone 4 public)."""
    private_key = Ed25519PrivateKey.generate()
    return private_key, private_key.public_key()


def sign_payload(private_key: Ed25519PrivateKey, payload: dict[str, Any]) -> str:
    """Sign canonical JSON payload and return base64-encoded Ed25519 signature."""
    sig = private_key.sign(canonical_json_bytes(payload))
    return base64.b64encode(sig).decode("ascii")


def verify_payload(
    public_key: Ed25519PublicKey, payload: dict[str, Any], signature_b64: str
) -> bool:
    """Verify base64 Ed25519 signature against canonical JSON payload."""
    try:
        sig = base64.b64decode(signature_b64.encode("ascii"), validate=True)
        public_key.verify(sig, canonical_json_bytes(payload))
        return True
    except (InvalidSignature, ValueError):
        return False
