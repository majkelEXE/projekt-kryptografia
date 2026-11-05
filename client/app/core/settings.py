"""Persistent desktop application settings stored with QSettings."""

from PySide6.QtCore import QSettings

ORGANIZATION_NAME = "projekt-kryptografia"
APPLICATION_NAME = "sss-signer"

_SERVER_ADDRESS_KEY = "server/address"


class AppSettings:
    """Read and write settings that survive application restarts."""

    def __init__(self) -> None:
        self._settings = QSettings(ORGANIZATION_NAME, APPLICATION_NAME)

    @property
    def server_address(self) -> str | None:
        """Server host and port, for example 192.168.1.100:8000."""
        value = self._settings.value(_SERVER_ADDRESS_KEY)
        return str(value) if value else None

    @server_address.setter
    def server_address(self, address: str) -> None:
        self._settings.setValue(_SERVER_ADDRESS_KEY, address)
