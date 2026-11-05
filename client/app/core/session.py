"""State of the logged-in user, kept in memory only."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Session:
    """Account and JWT received after a successful login."""

    user_id: int
    username: str
    access_token: str

    @property
    def auth_header(self) -> dict[str, str]:
        """HTTP header used by REST requests and the WebSocket handshake."""
        return {"Authorization": f"Bearer {self.access_token}"}
