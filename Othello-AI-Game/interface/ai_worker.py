"""Runs an AI search off the GUI thread.

The worker receives a COPY of the board and never touches GameManager.
Results come back through Qt signals, which Qt delivers on the GUI thread.
"""

from __future__ import annotations

from PySide6.QtCore import QObject, QRunnable, Signal


class WorkerSignals(QObject):
    finished = Signal(int, object, int)  # match_id, move, player
    failed = Signal(int, str)            # match_id, message


class AIWorker(QRunnable):
    def __init__(self, match_id: int, board, player: int, choose_move) -> None:
        super().__init__()
        self.setAutoDelete(False)  # the controller owns it until it reports
        self.signals = WorkerSignals()
        self._match_id = match_id
        self._board = board
        self._player = player
        self._choose_move = choose_move

    def run(self) -> None:
        try:
            move = self._choose_move(self._board, self._player)
        except Exception as exc:  # report, never crash the thread silently
            self.signals.failed.emit(self._match_id, f"{type(exc).__name__}: {exc}")
        else:
            self.signals.finished.emit(self._match_id, move, self._player)
