"""Message boxes shared by the tabs."""

from PySide6.QtWidgets import QMessageBox, QWidget


def show_not_implemented(parent: QWidget) -> None:
    QMessageBox.information(parent, "Niedostępne", "Jeszcze niezaimplementowane.")
