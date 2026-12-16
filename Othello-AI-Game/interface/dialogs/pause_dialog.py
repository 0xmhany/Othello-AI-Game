from __future__ import annotations

from PySide6.QtWidgets import QPushButton

from interface.components.common import label
from interface.dialogs.base import ModalDialog

RESUME, RESTART, MENU = "resume", "restart", "menu"


class PauseDialog(ModalDialog):
    """``choice`` is RESUME (also for Esc), RESTART or MENU after exec()."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent, 560)
        self.choice = RESUME
        self.body.addWidget(label("TAKE YOUR TIME", "eyebrow"))
        self.body.addSpacing(8)
        self.body.addWidget(label("Game paused.", "h2"))
        self.body.addSpacing(4)
        self.body.addWidget(label("Your board will be here when you're ready.", "muted"))
        self.body.addSpacing(14)
        for text, name, choice in (("Resume Game  →", "primary", RESUME),
                                   ("Restart Game", "secondary", RESTART),
                                   ("Return to Main Menu", "secondary", MENU)):
            btn = QPushButton(text)
            btn.setObjectName(name)
            btn.clicked.connect(lambda _=False, c=choice: self._pick(c))
            self.body.addWidget(btn)
            self.body.addSpacing(4)

    def _pick(self, choice: str) -> None:
        self.choice = choice
        self.accept()
