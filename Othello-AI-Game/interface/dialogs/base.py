from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QFrame, QVBoxLayout


class ModalDialog(QDialog):
    """Frameless rounded dialog; subclasses fill ``self.body`` (a QVBoxLayout)."""

    def __init__(self, parent=None, width: int = 560) -> None:
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        card = QFrame()
        card.setObjectName("modalCard")
        card.setFixedWidth(width)
        outer.addWidget(card)
        self.body = QVBoxLayout(card)
        self.body.setContentsMargins(40, 34, 40, 36)
        self.body.setSpacing(10)
