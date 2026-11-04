"""Sent and received signing requests with their results."""

from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from client.app.gui.widgets import (
    SIGN_REQUEST_STATUS_LABELS,
    Table,
    format_datetime,
    show_not_implemented,
)
from client.app.models import SignRequestStatus, SignRequestSummary


class HistoryTab(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._requests: list[SignRequestSummary] = []

        self._table = Table(
            ["Dokument", "Grupa", "Inicjator", "Status", "Zebrane udziały", "Odrzucenia", "Utworzono"]
        )
        self._table.itemSelectionChanged.connect(self._update_buttons)
        self._save_signature = QPushButton("Zapisz podpis…")
        self._save_signature.clicked.connect(lambda: show_not_implemented(self))
        buttons = QHBoxLayout()
        buttons.addWidget(self._save_signature)
        buttons.addStretch()

        layout = QVBoxLayout(self)
        layout.addWidget(self._table, stretch=1)
        layout.addLayout(buttons)
        self._update_buttons()

    def set_requests(self, requests: list[SignRequestSummary]) -> None:
        self._requests = sorted(requests, key=lambda request: request.created_at, reverse=True)
        self._table.set_rows([
            [
                request.doc_name,
                request.group_name,
                request.initiator_username,
                SIGN_REQUEST_STATUS_LABELS[request.status],
                f"{request.approvals} z {request.threshold}",
                str(request.rejections),
                format_datetime(request.created_at),
            ]
            for request in self._requests
        ])
        self._update_buttons()

    def _update_buttons(self) -> None:
        row = self._table.selected_row()
        self._save_signature.setEnabled(
            row is not None and self._requests[row].status is SignRequestStatus.COMPLETED
        )
