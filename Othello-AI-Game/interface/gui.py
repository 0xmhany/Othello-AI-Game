"""Main window and application entry point (``run``).

The window only wires screens to the GameController. All rules, state and
results come from the engine through the controller.
"""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QMainWindow,
                               QMessageBox, QPushButton, QStackedWidget,
                               QVBoxLayout, QWidget)

from interface import theme
from interface.components.common import label, repolish
from interface.controller import GameController
from interface.dialogs.how_to_play import HowToPlayDialog
from interface.dialogs.pause_dialog import MENU, RESTART, PauseDialog
from interface.dialogs.settings_dialog import SettingsDialog
from interface.screens.ai_information import AIInformationScreen
from interface.screens.game_screen import GameScreen
from interface.screens.game_setup import GameSetupScreen
from interface.screens.main_menu import MainMenuScreen
from interface.screens.results_screen import ResultsScreen
from interface.settings import Settings


class NavBar(QFrame):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("navbar")
        self.setFixedHeight(64)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(44, 0, 44, 0)
        lay.setSpacing(6)
        lay.addWidget(label("othello", "logo"))
        lay.addSpacing(6)
        lay.addWidget(label("AI", "badge"), 0, Qt.AlignmentFlag.AlignVCenter)
        lay.addStretch(1)
        self.menu_btn = QPushButton("Main menu")
        self.ai_btn = QPushButton("AI information")
        for b in (self.menu_btn, self.ai_btn):
            b.setObjectName("nav")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            lay.addWidget(b)
        lay.addSpacing(10)
        self.pill = label("Welcome", "pill")
        lay.addWidget(self.pill, 0, Qt.AlignmentFlag.AlignVCenter)

    def set_state(self, active: str | None, pill: str) -> None:
        self.menu_btn.setProperty("active", active == "menu")
        self.ai_btn.setProperty("active", active == "ai")
        repolish(self.menu_btn)
        repolish(self.ai_btn)
        self.pill.setText(pill)


class MainWindow(QMainWindow):
    def __init__(self, controller: GameController | None = None,
                 settings: Settings | None = None) -> None:
        super().__init__()
        self.setWindowTitle("Othello AI")
        self.setMinimumSize(1180, 760)
        self.resize(1360, 840)
        self.settings = settings or Settings(self)
        self.controller = controller or GameController(parent=self)

        root = QWidget()
        root.setObjectName("root")
        col = QVBoxLayout(root)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        self.nav = NavBar()
        self.stack = QStackedWidget()
        col.addWidget(self.nav)
        col.addWidget(self.stack, 1)
        self.setCentralWidget(root)

        self.menu = MainMenuScreen()
        self.setup = GameSetupScreen()
        self.game = GameScreen(self.controller, self.settings)
        self.ai_info = AIInformationScreen()
        self.results = ResultsScreen()
        for page in (self.menu, self.setup, self.game, self.ai_info, self.results):
            self.stack.addWidget(page)

        self.nav.menu_btn.clicked.connect(self._nav_menu)
        self.nav.ai_btn.clicked.connect(self._nav_ai)
        self.menu.play.connect(self.show_setup)
        self.menu.how_to_play.connect(self._how_to_play)
        self.menu.ai_info.connect(self.show_ai_info)
        self.menu.settings.connect(self._open_settings)
        self.menu.exit_app.connect(self.close)
        self.setup.start_requested.connect(self._start_match)
        self.ai_info.choose_challenge.connect(self.show_setup)
        self.game.pause_requested.connect(self._open_pause)
        self.results.play_again.connect(self._play_again)
        self.results.new_game.connect(self.show_setup)
        self.results.main_menu.connect(self.show_menu)
        self.controller.match_finished.connect(self._on_finished)
        self.controller.move_played.connect(lambda _p: self.settings.play_place())
        self.controller.error.connect(lambda m: QMessageBox.warning(self, "Othello AI", m))
        self.controller.state_changed.connect(self._sync_pill)
        self.show_menu()

    # ---- navigation ----------------------------------------------------
    def _go(self, page: QWidget, active, pill: str) -> None:
        self.stack.setCurrentWidget(page)
        self.nav.set_state(active, pill)

    def show_menu(self) -> None:
        self.controller.leave_match()
        self._go(self.menu, "menu", "Welcome")

    def show_setup(self) -> None:
        self.controller.leave_match()
        self.setup.refresh()
        self._go(self.setup, "menu", "New game")

    def show_ai_info(self) -> None:
        self.ai_info.refresh()
        self._go(self.ai_info, "ai", "AI guide")

    def show_game(self) -> None:
        self.game.refresh()
        self._go(self.game, None, "In play")

    def _sync_pill(self) -> None:
        if self.stack.currentWidget() is self.game:
            self.nav.pill.setText("Paused" if self.controller.paused else "In play")

    def _in_match(self) -> bool:
        return self.controller.active and self.stack.currentWidget() is self.game

    def _nav_menu(self) -> None:
        if self._in_match():
            self._open_pause()
        else:
            self.show_menu()

    def _nav_ai(self) -> None:
        if self._in_match():
            self._open_pause()
        else:
            self.show_ai_info()

    # ---- actions ---------------------------------------------------------
    def _start_match(self, config) -> None:
        try:
            self.controller.start_match(config)
        except ValueError as exc:
            QMessageBox.warning(self, "Othello AI", str(exc))
            return
        self.show_game()

    def _play_again(self) -> None:
        self.controller.restart()
        self.show_game()

    def _how_to_play(self) -> None:
        if HowToPlayDialog(self).exec():
            self.show_setup()

    def _open_settings(self) -> None:
        SettingsDialog(self.settings, self).exec()

    def _open_pause(self) -> None:
        self.controller.pause()
        dialog = PauseDialog(self)
        dialog.exec()
        if dialog.choice == RESTART:
            self.controller.restart()
        elif dialog.choice == MENU:
            self.show_menu()
        else:
            self.controller.resume()

    def _on_finished(self) -> None:
        mid = self.controller.match_id
        QTimer.singleShot(900, lambda: self._show_results(mid))

    def _show_results(self, match_id: int) -> None:
        if match_id != self.controller.match_id or self.stack.currentWidget() is not self.game:
            return
        result = self.controller.result()
        if result is not None:
            self.results.show_result(result)
            self._go(self.results, None, "Match complete")

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape and self._in_match():
            self._open_pause()
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event) -> None:
        self.controller.leave_match()
        self.controller._pool.waitForDone(3000)
        super().closeEvent(event)


def _app_icon() -> QIcon:
    """Draw the window / taskbar icon (four discs on a board), no asset file."""
    pixmap = QPixmap(256, 256)
    pixmap.fill(Qt.GlobalColor.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(theme.BOARD_FRAME))
    p.drawRoundedRect(0, 0, 256, 256, 52, 52)
    p.setBrush(QColor(theme.CELL_A))
    p.drawRoundedRect(16, 16, 224, 224, 36, 36)
    for x, y, color in ((34, 34, "#F5F5F0"), (134, 34, "#141414"),
                        (34, 134, "#141414"), (134, 134, "#F5F5F0")):
        p.setBrush(QColor(color))
        p.drawEllipse(x, y, 88, 88)
    p.end()
    return QIcon(pixmap)


def run(argv: list[str] | None = None) -> int:
    if sys.platform == "win32":
        # Without this, Windows shows Python's icon on the taskbar.
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("OthelloAI.Game")
    app = QApplication.instance() or QApplication(argv if argv is not None else sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName("Othello AI")
    app.setStyleSheet(theme.STYLESHEET)
    app.setWindowIcon(_app_icon())
    window = MainWindow()
    window.show()
    return app.exec()
