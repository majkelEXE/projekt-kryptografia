"""WebSocket notifications re-emitted as Qt signals.

The connection only signals that something changed. After a notification
the GUI downloads the current state over REST, so a lost message loses no data.
"""

from PySide6.QtCore import QObject, Signal


class NotificationClient(QObject):
    """Connection to WSS /ws authenticated with the JWT in the Authorization header.

    ``notification_received`` carries a ``client.app.models.Notification``.
    """

    notification_received = Signal(object)
    connected = Signal()
    disconnected = Signal()

    def open(self, server_address: str, access_token: str) -> None:
        """Connect to wss://<server_address>/ws."""
        raise NotImplementedError

    def close(self) -> None:
        raise NotImplementedError
