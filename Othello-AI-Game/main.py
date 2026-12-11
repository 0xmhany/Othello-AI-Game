"""Application entry point for Othello-AI-Game.

Launches the desktop GUI. Game rules live in ``game/``, algorithms in
``algorithms/`` and the interface in ``interface/``; this file only starts them.
"""

import sys


def main() -> int:
    """Start the GUI and return the process exit code."""
    try:
        from interface.gui import run
    except ImportError as exc:
        print(f"Could not start the GUI: {exc}")
        print("Install the dependencies with: python -m pip install -r requirements.txt")
        return 1
    return run()


if __name__ == "__main__":
    sys.exit(main())
