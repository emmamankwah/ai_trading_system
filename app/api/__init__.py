"""FastAPI Control Plane (Trust Zone 6 — loopback only in Phase 1)."""

from app.api.app import create_app

__all__ = ["create_app"]
