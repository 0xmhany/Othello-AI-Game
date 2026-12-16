"""AI adapter: the single place that maps a difficulty to a real algorithm.

The GUI and the controller never import an algorithm directly. They ask this
module for an ``Agent``. A difficulty is *available* only when its module can
be imported and exposes ``get_best_move(board, player)`` (the contract in
docs/integration_contracts.md). Otherwise ``describe`` explains why, and
nothing crashes: the GUI shows the algorithm as unavailable.

Mapping:   Easy -> Greedy,  Medium -> Minimax,  Hard -> Alpha-Beta Pruning.

Search depth: an algorithm module may define ``DEFAULT_DEPTH`` (an int); the
adapter shows it as "N plies". It is always read from the module, never
hardcoded here. To add or change an algorithm, edit only ``ALGORITHMS`` below.
"""

from __future__ import annotations

import importlib
import inspect
import logging
from dataclasses import dataclass
from typing import Callable, Optional

log = logging.getLogger(__name__)

Move = tuple[int, int]
DIFFICULTIES = ("Easy", "Medium", "Hard")


@dataclass(frozen=True)
class AlgorithmInfo:
    difficulty: str
    algorithm: str
    module: str
    tagline: str
    description: str
    function: str = "get_best_move"
    default_depth: Optional[str] = None  # only for facts that are true by design


@dataclass(frozen=True)
class Agent:
    info: AlgorithmInfo
    choose_move: Callable[[list, int], Optional[Move]]
    depth_label: str


@dataclass(frozen=True)
class AgentStatus:
    """Result of inspecting one difficulty: an agent, or the reason it is missing."""
    agent: Optional[Agent]
    reason: str = ""

    @property
    def available(self) -> bool:
        return self.agent is not None


ALGORITHMS: dict[str, AlgorithmInfo] = {
    "Easy": AlgorithmInfo(
        "Easy", "Greedy", "algorithms.greedy.greedy",
        "A quick, approachable first opponent.",
        "Chooses the legal move that flips the most discs right now. Fast and "
        "easy to understand, but it doesn't plan ahead.",
        default_depth="Immediate move only",
    ),
    "Medium": AlgorithmInfo(
        "Medium", "Minimax", "algorithms.minimax.minimax",
        "Looks ahead to find a stronger move.",
        "Explores possible moves and opponent replies, then chooses the move "
        "with the best expected outcome. Its search depth decides how far "
        "ahead it looks.",
        function="get_best_move_pruned",
    ),
    "Hard": AlgorithmInfo(
        "Hard", "Alpha-Beta Pruning", "algorithms.alpha_beta.alpha_beta",
        "Deeper strategy. A worthy challenge.",
        "Uses Minimax with alpha and beta values to skip branches that cannot "
        "improve the decision, which allows a deeper search.",
        function="get_best_move_timed",
    ),
}


def describe(difficulty: str) -> AgentStatus:
    """Inspect a difficulty and return its agent or the reason it is unavailable."""
    if difficulty not in ALGORITHMS:
        raise ValueError(f"unknown difficulty {difficulty!r}")
    info = ALGORITHMS[difficulty]
    try:
        module = importlib.import_module(info.module)
    except ModuleNotFoundError as exc:
        if exc.name and info.module.startswith(exc.name):
            return AgentStatus(None, f"module {info.module} is not in the project")
        reason = f"{info.module} needs a missing package: {exc.name}"
        log.warning("%s: %s", difficulty, reason)
        return AgentStatus(None, reason)
    except Exception as exc:  # a broken module must not crash the GUI...
        reason = f"{info.module} failed to import ({type(exc).__name__}: {exc})"
        log.warning("%s: %s", difficulty, reason)  # ...but is never silent
        return AgentStatus(None, reason)

    function = getattr(module, info.function, None)
    if not callable(function):
        return AgentStatus(None, f"{info.module} has no {info.function}(board, player)")
    try:
        inspect.signature(function).bind(None, None)
    except TypeError:
        return AgentStatus(None, f"{info.module}.{info.function} must accept "
                                 f"(board, player)")
    depth = getattr(module, "DEFAULT_DEPTH", None)
    if isinstance(depth, int) and not isinstance(depth, bool):
        depth_label = f"{depth} plies"
    else:
        depth_label = info.default_depth or "Set by the algorithm"
    return AgentStatus(Agent(info, function, depth_label))


def load_agent(difficulty: str) -> Optional[Agent]:
    """Return the real agent for ``difficulty`` or None if it is unavailable."""
    return describe(difficulty).agent


def unavailable_reason(difficulty: str) -> str:
    return describe(difficulty).reason


def is_available(difficulty: str) -> bool:
    return describe(difficulty).available
