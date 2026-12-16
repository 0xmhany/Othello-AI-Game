"""Application settings shared by the screens (and the sound effect)."""

from __future__ import annotations

import math
import struct
import tempfile
import wave
from pathlib import Path

from PySide6.QtCore import QObject, QUrl, Signal


def _make_click(path: Path) -> None:
    """Write a short soft 'disc placed' sound (no asset files needed)."""
    rate = 22050
    frames = bytearray()
    for i in range(int(rate * 0.09)):
        t = i / rate
        value = 0.45 * math.exp(-t * 50) * math.sin(2 * math.pi * 520 * t)
        frames += struct.pack("<h", int(32767 * value))
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(bytes(frames))


class Settings(QObject):
    changed = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.show_legal_moves = True
        self.show_coordinates = True
        self.sound_enabled = False
        self._effect = None

    def set(self, name: str, value: bool) -> None:
        setattr(self, name, bool(value))
        self.changed.emit()

    def play_place(self) -> None:
        if not self.sound_enabled:
            return
        try:
            if self._effect is None:
                from PySide6.QtMultimedia import QSoundEffect
                path = Path(tempfile.gettempdir()) / "othello_ai_place.wav"
                _make_click(path)
                self._effect = QSoundEffect(self)
                self._effect.setSource(QUrl.fromLocalFile(str(path)))
                self._effect.setVolume(0.5)
            self._effect.play()
        except Exception:  # no audio device / backend: the game still works
            self.sound_enabled = False
