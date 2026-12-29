"""WebSocket hub with exclusive first-frame ticket authentication (Security P1-2)."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.api.auth import AuthService

router = APIRouter(tags=["websocket"])


async def _handle_ws(websocket: WebSocket, channel: str) -> None:
    await websocket.accept()
    auth_service: AuthService = websocket.app.state.auth_service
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


@router.websocket("/ws/v1/dashboard")
async def ws_dashboard(websocket: WebSocket) -> None:
    await _handle_ws(websocket, "dashboard")


@router.websocket("/ws/v1/market")
async def ws_market(websocket: WebSocket) -> None:
    await _handle_ws(websocket, "market")
