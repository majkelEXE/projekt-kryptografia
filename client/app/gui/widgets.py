"""Widgets, labels and formatting shared by the main window tabs."""

from datetime import datetime

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)

from client.app.models import GroupStatus, InvitationStatus, ShareStatus, SignRequestStatus

GROUP_STATUS_LABELS = {
    GroupStatus.PROPOSED: "Czeka na akceptację",
    GroupStatus.DECLINED: "Odrzucona",
    GroupStatus.READY: "Gotowa do utworzenia klucza",
    GroupStatus.GENERATING: "Tworzenie klucza",
    GroupStatus.ACTIVE: "Aktywna",
    GroupStatus.FAILED: "Tworzenie klucza nieudane",
}
INVITATION_STATUS_LABELS = {
    InvitationStatus.PENDING: "Oczekuje",
    InvitationStatus.ACCEPTED: "Zaakceptowane",
    InvitationStatus.DECLINED: "Odrzucone",
}
SHARE_STATUS_LABELS = {
    ShareStatus.AWAITING: "Niezapisany",
    ShareStatus.SAVED: "Zapisany",
}
SIGN_REQUEST_STATUS_LABELS = {
    SignRequestStatus.PENDING: "Oczekuje",
    SignRequestStatus.COMPLETED: "Podpisana",
    SignRequestStatus.FAILED: "Nieudana",
    SignRequestStatus.CANCELLED: "Anulowana",
    SignRequestStatus.EXPIRED: "Wygasła",
}


def show_not_implemented(parent: QWidget) -> None:
    QMessageBox.information(parent, "Niedostępne", "Jeszcze niezaimplementowane.")


def format_datetime(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M")


def short_hex(value: str | None, length: int = 16) -> str:
    """Shorten key IDs and hashes for tables; full values are shown in details."""
    if not value:
        return "—"
    return value if len(value) <= length else f"{value[:length]}…"


class Table(QTableWidget):
    """Read-only table that selects whole rows, one at a time."""

    def __init__(self, headers: list[str]) -> None:
        super().__init__(0, len(headers))
        self.setHorizontalHeaderLabels(headers)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.verticalHeader().hide()
        self.horizontalHeader().setStretchLastSection(True)

    def set_rows(self, rows: list[list[str]]) -> None:
        self.clearSelection()
        self.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for column, value in enumerate(row):
                self.setItem(row_index, column, QTableWidgetItem(value))
        self.resizeColumnsToContents()

    def selected_row(self) -> int | None:
        rows = self.selectionModel().selectedRows()
        return rows[0].row() if rows else None


class FileField(QWidget):
    """Read-only path with a button that opens a file dialog."""

    path_changed = Signal(str)

    def __init__(self, caption: str, file_filter: str = "") -> None:
        super().__init__()
        self._caption = caption
        self._filter = file_filter
        self._path = QLineEdit()
        self._path.setReadOnly(True)
        self._path.setPlaceholderText("Nie wybrano pliku")
        button = QPushButton("Wybierz…")
        button.clicked.connect(self._choose)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._path, stretch=1)
        layout.addWidget(button)

    def path(self) -> str:
        return self._path.text()

    def _choose(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, self._caption, "", self._filter)
        if path:
            self._path.setText(path)
            self.path_changed.emit(path)
