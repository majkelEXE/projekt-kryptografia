"""WebSocket notifications."""

from fastapi import APIRouter, WebSocket, status

router = APIRouter(tags=["notifications"])


@router.websocket("/ws")
async def notifications(websocket: WebSocket) -> None:
    """Authenticate with the bearer JWT from the Authorization header and send events."""
    await websocket.accept()
    await websocket.close(code=status.WS_1011_INTERNAL_ERROR, reason="Not implemented")
