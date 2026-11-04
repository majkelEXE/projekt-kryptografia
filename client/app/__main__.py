"""Desktop application entry point: python -m client.app."""

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel

from client.app.settings import APPLICATION_NAME, ORGANIZATION_NAME


def main() -> int:
    app = QApplication(sys.argv)
    app.setOrganizationName(ORGANIZATION_NAME)
    app.setApplicationName(APPLICATION_NAME)
    app.setApplicationDisplayName("Grupowe podpisywanie dokumentów")

    window = QLabel("Aplikacja w budowie")
    window.setAlignment(Qt.AlignmentFlag.AlignCenter)
    window.resize(480, 240)
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
