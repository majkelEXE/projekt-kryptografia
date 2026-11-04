"""Desktop application entry point: python -m client.app."""

import sys

from PySide6.QtWidgets import QApplication

from client.app.gui.login_window import LoginWindow
from client.app.settings import APPLICATION_NAME, ORGANIZATION_NAME, AppSettings


def main() -> int:
    app = QApplication(sys.argv)
    app.setOrganizationName(ORGANIZATION_NAME)
    app.setApplicationName(APPLICATION_NAME)
    app.setApplicationDisplayName("Grupowe podpisywanie dokumentów")

    settings = AppSettings()
    login_window = LoginWindow(settings.server_address)

    def handle_login(address: str, username: str, password: str) -> None:
        settings.server_address = address
        login_window.show_error("Logowanie nie jest jeszcze zaimplementowane.")

    login_window.submitted.connect(handle_login)
    login_window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
