"""Encrypted share files stored on this computer."""

from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from client.app.gui.widgets import Table, short_hex, show_not_implemented
from client.app.models import GroupDetail, LocalShare


class MySharesTab(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._table = Table(["Etykieta", "Grupa", "Identyfikator klucza", "Plik"])
        self._table.itemSelectionChanged.connect(self._update_buttons)

        hint = QLabel(
            "Pliki udziałów są zaszyfrowane hasłami. Lista pokazuje tylko ich jawne "
            "metadane, więc nie wymaga podawania haseł."
        )
        hint.setWordWrap(True)

        add = QPushButton("Dodaj plik udziału…")
        add.clicked.connect(lambda: show_not_implemented(self))
        self._remove = QPushButton("Usuń z listy")
        self._remove.clicked.connect(lambda: show_not_implemented(self))
        buttons = QHBoxLayout()
        buttons.addWidget(add)
        buttons.addWidget(self._remove)
        buttons.addStretch()

        layout = QVBoxLayout(self)
        layout.addWidget(hint)
        layout.addWidget(self._table, stretch=1)
        layout.addLayout(buttons)
        self._update_buttons()

    def set_shares(self, shares: list[LocalShare], groups: list[GroupDetail]) -> None:
        group_names = {group.key_id: group.name for group in groups if group.key_id}
        self._table.set_rows([
            [
                share.label,
                group_names.get(share.key_id, "nieznana grupa"),
                short_hex(share.key_id),
                str(share.path),
            ]
            for share in shares
        ])
        self._update_buttons()

    def _update_buttons(self) -> None:
        self._remove.setEnabled(self._table.selected_row() is not None)
