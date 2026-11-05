"""Registry of open WebSocket connections used for notifications and presence."""

from collections.abc import Iterable

from fastapi import WebSocket

from server.app.schemas import WsEvent


class ConnectionHub:
    """Keep one open WebSocket per logged-in user.

    Until the hub is implemented nobody is online and notifications are dropped.
    Clients do not lose data that way: after an event they reload it over REST.
    """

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
        return False

    async def notify(self, user_ids: Iterable[int], event: WsEvent) -> None:
        """Send the event to every listed user who is online and skip the rest."""


hub = ConnectionHub()
