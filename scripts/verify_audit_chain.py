"""Audit SHA-256 hash-chain verifier CLI."""

from __future__ import annotations

from app.db.audit import InMemoryAuditLog


def verify_in_memory_demo() -> int:
    log = InMemoryAuditLog()
    ok, last_seq = log.verify_chain()
    print(f"Audit chain status: ok={ok}, last_seq={last_seq}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(verify_in_memory_demo())
