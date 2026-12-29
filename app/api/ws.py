"""WebSocket hub with exclusive first-frame ticket authentication (Security P1-2)."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.api.auth import AuthService

router = APIRouter(tags=["websocket"])


class WsConnectionHub:
    """Tracks authenticated WebSocket clients for live dashboard event broadcast."""

    def __init__(self) -> None:
        self._channels: dict[str, set[WebSocket]] = {"dashboard": set(), "market": set()}
        self._seq = 0

    def register(self, channel: str, ws: WebSocket) -> None:
        self._channels.setdefault(channel, set()).add(ws)

    def unregister(self, channel: str, ws: WebSocket) -> None:
        self._channels.get(channel, set()).discard(ws)

    async def broadcast(self, channel: str, event_type: str, payload: dict[str, Any]) -> None:
        clients = list(self._channels.get(channel, ()))
        if not clients:
            return
        seq: int | None = None
        if channel == "dashboard":
            self._seq += 1
            seq = self._seq
        envelope = {
            "channel": channel,
            "type": event_type,
            "seq": seq,
            "sent_at_utc": datetime.now(UTC).isoformat(),
            "payload": payload,
        }
        for ws in clients:
            try:
                await ws.send_json(envelope)
            except Exception:
                self.unregister(channel, ws)


async def _handle_ws(websocket: WebSocket, channel: str) -> None:
    await websocket.accept()
    auth_service: AuthService = websocket.app.state.auth_service
    hub: WsConnectionHub = websocket.app.state.ws_hub
    try:
        raw = await asyncio.wait_for(websocket.receive_json(), timeout=5.0)
    except (TimeoutError, ValueError, WebSocketDisconnect):
        await websocket.close(code=4401)
        return

    if (
        not isinstance(raw, dict)
        or raw.get("type") != "auth"
        or not isinstance(raw.get("ticket"), str)
    ):
        await websocket.close(code=4401)
        return

    ticket_rec = auth_service.consume_ws_ticket(raw["ticket"], channel)
    if ticket_rec is None:
        await websocket.close(code=4401)
        return

    hub.register(channel, websocket)
    await websocket.send_json(
        {
            "channel": channel,
            "type": "hello",
            "seq": 0 if channel == "dashboard" else None,
            "sent_at_utc": datetime.now(UTC).isoformat(),
            "payload": {"user": ticket_rec.user.username},
        }
    )

    try:
        while True:
            await asyncio.sleep(5.0)
            await websocket.send_json(
                {
                    "channel": channel,
                    "type": "heartbeat",
                    "seq": None,
                    "sent_at_utc": datetime.now(UTC).isoformat(),
                    "payload": {},
                }
            )
    except WebSocketDisconnect:
        return
    finally:
        hub.unregister(channel, websocket)


@router.websocket("/ws/v1/dashboard")
async def ws_dashboard(websocket: WebSocket) -> None:
    await _handle_ws(websocket, "dashboard")


@router.websocket("/ws/v1/market")
async def ws_market(websocket: WebSocket) -> None:
    await _handle_ws(websocket, "market")
