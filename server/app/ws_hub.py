"""Registry of open WebSocket connections used for notifications and presence."""

from collections.abc import Iterable

from fastapi import WebSocket

from server.app.schemas import WsEvent


class ConnectionHub:
    """Keep one open WebSocket per logged-in user."""

    def __init__(self) -> None:
        self._connections: dict[int, WebSocket] = {}

    async def connect(self, user_id: int, websocket: WebSocket) -> None:
        """Accept the connection and register it, replacing an older one."""
        raise NotImplementedError

    def disconnect(self, user_id: int) -> None:
        """Forget the user's connection."""
        raise NotImplementedError

    def is_online(self, user_id: int) -> bool:
        """Return True when the user has an open connection."""
        raise NotImplementedError

    async def notify(self, user_ids: Iterable[int], event: WsEvent) -> None:
        """Send the event to every listed user who is online and skip the rest."""
        raise NotImplementedError


hub = ConnectionHub()
