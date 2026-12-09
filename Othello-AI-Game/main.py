"""Application entry point for Othello-AI-Game.

Only the game engine is implemented so far, so there is nothing to launch yet.
During the integration phase, ``main()`` will connect the interface and the AI
agents to the engine. Game rules belong in ``game/``, never in this file.
"""


def main() -> None:
    """Report the project status until the application can be launched."""
    print("Othello AI Game")
    print("The game engine is implemented.")
    print("The GUI and AI are not implemented yet, so the game cannot be "
          "played.")
    print("To check the engine, run: python -m pytest")


if __name__ == "__main__":
    main()
