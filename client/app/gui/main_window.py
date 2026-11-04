"""Main window with side navigation between the application views."""

from html import escape

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from client.app.session import Session

TAB_TITLES = (
    "Moje grupy",
    "Nowa grupa",
    "Moje udziały",
    "Nowy podpis",
    "Prośby do mnie",
    "Historia",
    "Weryfikacja",
)


def _placeholder_page(title: str) -> QWidget:
    label = QLabel(f"{title}\n\nWidok w przygotowaniu")
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return label


class MainWindow(QMainWindow):
    """Navigation, the current view and the logged-in user's controls."""

    logout_requested = Signal()

    def __init__(self, session: Session) -> None:
        super().__init__()
        self.setWindowTitle("Grupowe podpisywanie dokumentów")
        self.resize(960, 640)

        self._navigation = QListWidget()
        self._navigation.setFixedWidth(200)
        self._pages = QStackedWidget()
        for title in TAB_TITLES:
            self._navigation.addItem(title)
            self._pages.addWidget(_placeholder_page(title))
        self._navigation.currentRowChanged.connect(self._pages.setCurrentIndex)
        self._navigation.setCurrentRow(0)

        user_label = QLabel(f"Zalogowano jako: <b>{escape(session.username)}</b>")
        logout_button = QPushButton("Wyloguj")
        logout_button.clicked.connect(self.logout_requested.emit)

        header = QHBoxLayout()
        header.addWidget(user_label)
        header.addStretch()
        header.addWidget(logout_button)

        body = QHBoxLayout()
        body.addWidget(self._navigation)
        body.addWidget(self._pages, stretch=1)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addLayout(header)
        layout.addLayout(body, stretch=1)
        self.setCentralWidget(central)

    def show_status(self, message: str) -> None:
        """Show a persistent message in the status bar."""
        self.statusBar().showMessage(message)
