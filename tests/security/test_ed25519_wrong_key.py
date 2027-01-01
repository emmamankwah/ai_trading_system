"""Unit tests for Ed25519 signing/verification rejecting wrong public keys."""

from __future__ import annotations

import pytest

from app.core.crypto import generate_ed25519_keypair, sign_payload, verify_payload


@pytest.mark.security
def test_ed25519_signature_rejects_wrong_key_and_tampered_payload() -> None:
    priv_a, pub_a = generate_ed25519_keypair()
    _priv_b, pub_b = generate_ed25519_keypair()
    payload = {"symbol": "EURUSD", "volume": "0.30", "risk_usd": "50.00"}
    sig = sign_payload(priv_a, payload)

    assert verify_payload(pub_a, payload, sig) is True
    assert verify_payload(pub_b, payload, sig) is False
    assert verify_payload(pub_a, {**payload, "volume": "0.99"}, sig) is False
