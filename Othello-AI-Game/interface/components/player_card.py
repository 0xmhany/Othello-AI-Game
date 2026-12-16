from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout

from interface.components.common import DiscIcon, label, repolish


class PlayerCard(QFrame):
    def __init__(self, color: int, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        self.setProperty("active", False)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 20)
        lay.setSpacing(6)
        top = QHBoxLayout()
        top.setSpacing(14)
        self.disc = DiscIcon(color, 52)
        names = QVBoxLayout()
        names.setSpacing(0)
        self.name = label("", "h3")
        self.subtitle = label("", "small")
        names.addWidget(self.name)
        names.addWidget(self.subtitle)
        top.addWidget(self.disc)
        top.addLayout(names)
        top.addStretch(1)
        lay.addLayout(top)
        count = QHBoxLayout()
        self.count = label("2", "big")
        unit = label("discs", "small")
        count.addWidget(self.count, 0, Qt.AlignmentFlag.AlignBottom)
        count.addWidget(unit, 0, Qt.AlignmentFlag.AlignBottom)
        count.addStretch(1)
        lay.addSpacing(6)
        lay.addLayout(count)
        self.detail = label("", "small")
        self.status = label("", "small")
        lay.addWidget(self.detail)
        lay.addWidget(self.status)

    def update_card(self, color: int, name: str, subtitle: str, count: int,
                    detail: str, status: str, active: bool, status_accent: bool) -> None:
        self.disc.set_color(color)
        self.name.setText(name)
        self.subtitle.setText(subtitle)
        self.count.setText(str(count))
        self.detail.setText(detail)
        self.detail.setVisible(bool(detail))
        self.status.setText(status)
        self.status.setObjectName("accent" if status_accent else "small")
        repolish(self.status)
        self.setProperty("active", active)
        repolish(self)
