"""GUI integration tests: controller + real engine + real Greedy agent.

Skipped automatically if PySide6 is not installed.
"""

import random
import threading
import time

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QCoreApplication  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from game import BLACK, WHITE, GameManager, create_board  # noqa: E402
from interface.ai_adapter import (ALGORITHMS, Agent, describe, is_available,  # noqa: E402
                                  load_agent)
from interface.controller import (MODE_AI, MODE_PVP, GameConfig,  # noqa: E402
                                  GameController, format_move)


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def wait_until(cond, timeout=10.0):
    end = time.time() + timeout
    while time.time() < end:
        QCoreApplication.processEvents()
        if cond():
            return True
        time.sleep(0.003)
    return False


@pytest.fixture
def ctl(app):
    c = GameController(ai_delay_ms=0)
    yield c
    c.leave_match()
    c._pool.waitForDone(3000)


def pvp(color=BLACK):
    return GameConfig(MODE_PVP, color)


def ai(color=BLACK, diff="Easy"):
    return GameConfig(MODE_AI, color, diff)


# ---- adapter -----------------------------------------------------------
def test_each_difficulty_loads_its_real_algorithm():
    import algorithms.alpha_beta.alpha_beta as ab_mod
    import algorithms.greedy.greedy as greedy_mod
    import algorithms.minimax.minimax as mm_mod
    assert load_agent("Easy").choose_move is greedy_mod.get_best_move
    assert load_agent("Medium").choose_move is mm_mod.get_best_move
    assert load_agent("Hard").choose_move is ab_mod.get_best_move
    assert load_agent("Easy").info.algorithm == "Greedy"
    assert load_agent("Medium").info.algorithm == "Minimax"
    assert load_agent("Hard").info.algorithm == "Alpha-Beta Pruning"
    assert all(is_available(d) for d in ("Easy", "Medium", "Hard"))
    assert set(ALGORITHMS) == {"Easy", "Medium", "Hard"}


def test_search_depths_come_from_the_algorithm_modules():
    import algorithms.alpha_beta.alpha_beta as ab_mod
    import algorithms.minimax.minimax as mm_mod
    assert load_agent("Easy").depth_label == "Immediate move only"
    assert load_agent("Medium").depth_label == f"{mm_mod.DEFAULT_DEPTH} plies"
    assert load_agent("Hard").depth_label == f"{ab_mod.DEFAULT_DEPTH} plies"


def _fake_algorithm(monkeypatch, name, module, **attrs):
    """Point difficulty ``name`` at a fake module (for adapter error tests)."""
    import dataclasses
    import sys
    import types
    if module is not None:
        mod = types.ModuleType("fake_algo_for_tests")
        for key, value in attrs.items():
            setattr(mod, key, value)
        monkeypatch.setitem(sys.modules, "fake_algo_for_tests", mod)
        path = "fake_algo_for_tests"
    else:
        path = "algorithms.nothing_here.nothing"
    info = dataclasses.replace(ALGORITHMS[name], module=path)
    monkeypatch.setitem(ALGORITHMS, name, info)


def test_adapter_reports_a_missing_module_without_crashing(monkeypatch):
    _fake_algorithm(monkeypatch, "Hard", None)
    status = describe("Hard")
    assert not status.available and "not in the project" in status.reason
    assert load_agent("Hard") is None and not is_available("Hard")


def test_adapter_reports_a_module_without_get_best_move(monkeypatch):
    _fake_algorithm(monkeypatch, "Hard", True)
    assert "no get_best_move" in describe("Hard").reason


def test_adapter_reports_a_wrong_signature(monkeypatch):
    _fake_algorithm(monkeypatch, "Hard", True, get_best_move=lambda board: None)
    status = describe("Hard")
    assert not status.available and "must accept (board, player)" in status.reason


def test_adapter_reports_a_module_that_fails_to_import(monkeypatch, tmp_path, caplog):
    import sys
    import dataclasses
    (tmp_path / "broken_algo_for_tests.py").write_text("raise RuntimeError('boom')\n")
    monkeypatch.syspath_prepend(str(tmp_path))
    sys.modules.pop("broken_algo_for_tests", None)
    monkeypatch.setitem(ALGORITHMS, "Medium",
                        dataclasses.replace(ALGORITHMS["Medium"], module="broken_algo_for_tests"))
    with caplog.at_level("WARNING"):
        status = describe("Medium")
    assert not status.available and "RuntimeError: boom" in status.reason
    assert "boom" in caplog.text          # reported in the log, never swallowed


def test_unavailable_difficulty_cannot_start_and_explains_why(ctl, monkeypatch):
    _fake_algorithm(monkeypatch, "Hard", None)
    with pytest.raises(ValueError, match="Hard is not available: .*not in the project"):
        ctl.start_match(ai(BLACK, "Hard"))
    assert not ctl.active


def test_invalid_config_rejected(ctl):
    with pytest.raises(ValueError):
        ctl.start_match(GameConfig("coop", BLACK))
    with pytest.raises(ValueError):
        ctl.start_match(GameConfig(MODE_AI, BLACK, None))


# ---- human vs human ----------------------------------------------------
def test_pvp_black_always_starts_for_either_player1_colour(ctl):
    for color in (BLACK, WHITE):
        ctl.start_match(pvp(color))
        assert ctl.state.current_player == BLACK
        assert not ctl.thinking
        assert not ctl.is_ai(BLACK) and not ctl.is_ai(WHITE)
        first = ctl.player_name(BLACK)
        assert first == ("Player 1" if color == BLACK else "Player 2")


def test_pvp_no_ai_is_created(app):
    calls = []
    c = GameController(agent_loader=lambda d: calls.append(d), ai_delay_ms=0)
    c.start_match(pvp())
    assert calls == [] and c.algorithm_name is None


def test_pvp_legal_move_applied_and_illegal_rejected(ctl):
    ctl.start_match(pvp())
    rejected = []
    ctl.rejected.connect(rejected.append)
    before = ctl.state
    assert ctl.human_move(0, 0) is False          # not a legal opening move
    assert rejected and ctl.state == before        # nothing changed
    legal = ctl.manager.get_valid_moves()
    assert ctl.human_move(*legal[0]) is True
    state = ctl.state
    assert state.move_number == 1 and state.current_player == WHITE
    assert sum(ctl.manager.get_score().values()) == 5


def test_pvp_full_game_with_passes_reaches_correct_result(ctl):
    rng = random.Random(7)
    finished = []
    ctl.match_finished.connect(lambda: finished.append(1))
    ctl.start_match(pvp(WHITE))
    guard = 0
    while ctl.active and guard < 200:
        move = rng.choice(ctl.manager.get_valid_moves())
        assert ctl.human_move(*move)
        guard += 1
    state = ctl.state
    assert state.game_over and finished == [1]
    result = ctl.result()
    score = ctl.manager.get_score()
    assert (result.black_score, result.white_score) == (score[BLACK], score[WHITE])
    assert result.total_moves == state.move_number
    assert result.winner == state.winner
    # Further clicks are ignored once the game is over.
    assert ctl.human_move(2, 3) is False


def test_pass_notice_is_shown_by_controller(ctl):
    # Play random PvP games until one contains a pass; check the notice text.
    for seed in range(40):
        rng = random.Random(seed)
        ctl.start_match(pvp())
        while ctl.active:
            ctl.human_move(*rng.choice(ctl.manager.get_valid_moves()))
            if ctl.state.pass_history and ctl.notice:
                assert "no legal moves" in ctl.notice
                return
    pytest.skip("no pass occurred in sampled games")


# ---- human vs ai (real Greedy) -----------------------------------------
def test_human_black_greedy_answers_with_legal_move(ctl):
    ctl.start_match(ai(BLACK))
    assert ctl.can_human_move
    move = ctl.manager.get_valid_moves()[0]
    assert ctl.human_move(*move)
    assert wait_until(lambda: ctl.state.move_number == 2)
    state = ctl.state
    assert state.move_history[1]["player"] == WHITE
    from algorithms.greedy.greedy import get_best_move
    # Greedy is deterministic: replay the position on a fresh manager.
    ref = GameManager()
    ref.play_move(move, BLACK)
    assert state.move_history[1]["move"] == get_best_move(ref.get_state().board, WHITE)
    assert ctl.can_human_move


def test_human_white_ai_moves_first(ctl):
    ctl.start_match(ai(WHITE))
    assert wait_until(lambda: ctl.state.move_number == 1)
    assert ctl.state.move_history[0]["player"] == BLACK
    assert ctl.state.current_player == WHITE and ctl.can_human_move


def test_board_input_blocked_while_ai_thinks(app):
    release = threading.Event()

    def slow(board, player):
        release.wait(5)
        from algorithms.greedy.greedy import get_best_move
        return get_best_move(board, player)

    agent = Agent(ALGORITHMS["Easy"], slow, "test")
    c = GameController(agent_loader=lambda d: agent, ai_delay_ms=0)
    c.start_match(ai(BLACK))
    c.human_move(*c.manager.get_valid_moves()[0])
    assert c.thinking and not c.can_human_move
    assert c.human_move(0, 0) is False
    release.set()
    assert wait_until(lambda: not c.thinking and c.state.move_number == 2)
    c._pool.waitForDone(3000)


def test_stale_ai_result_is_discarded_after_restart(app):
    release = threading.Event()

    def slow(board, player):
        release.wait(5)
        from algorithms.greedy.greedy import get_best_move
        return get_best_move(board, player)

    agent = Agent(ALGORITHMS["Easy"], slow, "test")
    c = GameController(agent_loader=lambda d: agent, ai_delay_ms=0)
    c.start_match(ai(BLACK))
    c.human_move(*c.manager.get_valid_moves()[0])
    assert c.thinking
    old = c.match_id
    c.restart()                                   # new match while AI computes
    assert c.match_id != old and c.state.move_number == 0
    release.set()
    wait_until(lambda: False, 0.5)                # let the stale result arrive
    assert c.state.move_number == 0               # it was NOT applied
    assert c.can_human_move
    c._pool.waitForDone(3000)


def test_pause_does_not_change_state_and_defers_ai(app):
    release = threading.Event()

    def slow(board, player):
        release.wait(5)
        from algorithms.greedy.greedy import get_best_move
        return get_best_move(board, player)

    agent = Agent(ALGORITHMS["Easy"], slow, "test")
    c = GameController(agent_loader=lambda d: agent, ai_delay_ms=0)
    c.start_match(ai(BLACK))
    c.human_move(*c.manager.get_valid_moves()[0])
    c.pause()
    frozen = c.state
    release.set()
    wait_until(lambda: False, 0.4)
    assert c.state == frozen                      # AI result waits for Resume
    assert not c.can_human_move
    c.resume()
    assert wait_until(lambda: c.state.move_number == 2)
    c._pool.waitForDone(3000)


def test_full_game_human_vs_greedy_finishes_with_engine_result(ctl):
    rng = random.Random(3)
    ctl.start_match(ai(BLACK))
    steps = 0
    while ctl.active and steps < 300:
        if ctl.can_human_move:
            ctl.human_move(*rng.choice(ctl.manager.get_valid_moves()))
        else:
            wait_until(lambda: ctl.can_human_move or not ctl.active, 5)
        steps += 1
    state = ctl.state
    assert state.game_over
    result = ctl.result()
    score = ctl.manager.get_score()
    assert result.black_score == score[BLACK] and result.white_score == score[WHITE]
    expected = {None: "Draw.", BLACK: "Victory.", WHITE: "Defeat."}[state.winner]
    assert result.title == expected


def test_restart_creates_fresh_game(ctl):
    ctl.start_match(pvp())
    ctl.human_move(*ctl.manager.get_valid_moves()[0])
    ctl.restart()
    state = ctl.state
    assert state.board == create_board() and state.move_number == 0
    assert state.move_history == [] and state.current_player == BLACK


def test_format_move_uses_a1_zero_based():
    assert format_move((0, 0)) == "A1"
    assert format_move((3, 2)) == "C4"
    assert format_move((7, 7)) == "H8"


# ---- every difficulty through controller, worker and engine --------------
@pytest.mark.parametrize("difficulty", ["Easy", "Medium", "Hard"])
@pytest.mark.parametrize("human", [BLACK, WHITE])
def test_every_difficulty_plays_a_legal_reply_through_the_controller(ctl, difficulty, human):
    ctl.start_match(ai(human, difficulty))
    agent = load_agent(difficulty)
    assert ctl.algorithm_name == agent.info.algorithm
    if human == BLACK:
        assert ctl.human_move(*ctl.manager.get_valid_moves()[0])
    assert wait_until(lambda: any(e["player"] == -human for e in ctl.state.move_history), 20)
    ai_event = next(e for e in ctl.state.move_history if e["player"] == -human)
    assert ai_event["flipped_count"] >= 1             # accepted by the engine
    assert wait_until(lambda: ctl.can_human_move, 20)  # control returns to the human


@pytest.mark.parametrize("difficulty", ["Medium", "Hard"])
def test_search_ai_answers_with_the_algorithms_own_move(ctl, difficulty):
    """The move on the board is what the real algorithm returns for that position."""
    agent = load_agent(difficulty)
    ctl.start_match(ai(BLACK, difficulty))
    first = ctl.manager.get_valid_moves()[0]
    ctl.human_move(*first)
    assert wait_until(lambda: ctl.state.move_number == 2, 20)
    ref = GameManager()
    ref.play_move(first, BLACK)
    expected = agent.choose_move(ref.get_state().board, WHITE)
    assert ctl.state.move_history[1]["move"] == expected


def test_gui_event_loop_stays_responsive_during_a_real_search(app):
    """A depth-4 Minimax search (about 2 s) must not block the Qt event loop."""
    from PySide6.QtCore import QThreadPool, QTimer
    from interface.ai_worker import AIWorker
    from game.rules import get_next_player, get_valid_moves, make_move
    rng = random.Random(2)
    board, player = create_board(), BLACK
    for _ in range(24):
        board = make_move(board, rng.choice(get_valid_moves(board, player)), player)
        player = get_next_player(board, player)
    done, gaps, last = [], [], [time.perf_counter()]
    worker = AIWorker(1, board, player, load_agent("Medium").choose_move)
    worker.signals.finished.connect(lambda *a: done.append(a))
    timer = QTimer()
    timer.setInterval(10)

    def tick():
        now = time.perf_counter()
        gaps.append(now - last[0])
        last[0] = now
    timer.timeout.connect(tick)
    timer.start()
    pool = QThreadPool()
    pool.start(worker)
    assert wait_until(lambda: bool(done), 60)
    timer.stop()
    pool.waitForDone()
    assert len(gaps) > 20 and max(gaps) < 0.5      # UI kept running (measured ~0.02 s)


@pytest.mark.parametrize("difficulty", ["Easy", "Medium", "Hard"])
def test_window_can_start_a_game_with_each_difficulty(app, difficulty):
    from interface.gui import MainWindow
    w = MainWindow()
    w.show()
    w.show_setup()
    assert all(card.isEnabled() for card in w.setup.diff_cards.values())
    w.setup._set_difficulty(difficulty)
    assert w.setup.config().difficulty == difficulty
    w.setup._set_color(WHITE)                          # AI opens
    w.setup._start()
    assert w.stack.currentWidget() is w.game
    assert w.controller.algorithm_name == ALGORITHMS[difficulty].algorithm
    assert wait_until(lambda: w.controller.state.move_number == 1, 20)
    w.show_menu()
    w.controller._pool.waitForDone(5000)
    w.close()


def test_setup_screen_marks_an_unavailable_algorithm(app, monkeypatch):
    from interface.screens.game_setup import GameSetupScreen
    _fake_algorithm(monkeypatch, "Hard", None)
    screen = GameSetupScreen()
    assert not screen.diff_cards["Hard"].isEnabled()
    assert screen.diff_tags["Hard"].text() == "UNAVAILABLE"
    assert "not in the project" in screen.diff_cards["Hard"].toolTip()
    assert screen.diff_cards["Medium"].isEnabled()


def test_ai_information_screen_reports_availability(app, monkeypatch):
    from PySide6.QtWidgets import QLabel
    from interface.screens.ai_information import AIInformationScreen
    screen = AIInformationScreen()
    texts = [l.text() for l in screen.findChildren(QLabel)]
    assert texts.count("Available") == 3
    assert load_agent("Medium").depth_label in texts
    assert load_agent("Hard").depth_label in texts
    _fake_algorithm(monkeypatch, "Hard", None)
    screen.refresh()
    texts = [l.text() for l in screen.findChildren(QLabel)]
    assert texts.count("Available") == 2 and "Unavailable" in texts


# ---- widgets -----------------------------------------------------------
def test_window_navigation_and_settings_smoke(app):
    from interface.gui import MainWindow
    w = MainWindow()
    w.show()
    w.show_setup()
    w.setup._set_mode(MODE_PVP)
    assert not w.setup.diff_cards["Easy"].isEnabled()
    w.setup._start()
    assert w.stack.currentWidget() is w.game
    w.settings.set("show_legal_moves", False)
    assert w.game.board._show_legal is False
    w.settings.set("show_coordinates", False)
    assert w.game.board._show_coords is False
    w.show_ai_info()
    w.show_menu()
    assert not w.controller.active
    w.close()


def test_board_click_maps_to_engine_coordinates(app):
    from PySide6.QtCore import QPointF
    from interface.components.board_widget import BoardWidget
    b = BoardWidget()
    b.resize(600, 600)
    clicks = []
    b.cell_clicked.connect(lambda r, c: clicks.append((r, c)))
    b.set_interactive(True)
    x0, y0, side, frame, cell = b._layout()
    for (r, c) in ((0, 0), (3, 2), (7, 7)):
        pos = QPointF(x0 + frame + (c + .5) * cell, y0 + frame + (r + .5) * cell)
        assert b._cell_at(pos) == (r, c)
    assert b._cell_at(QPointF(1, 1)) is None


# ---- regressions found by the final audit --------------------------------
def _scripted_game_with_human_pass():
    """Find a game where BLACK must pass and, after WHITE's extra move,
    BLACK can move again. Returns the list of (player, move) in order."""
    for seed in range(5000):
        rng = random.Random(seed)
        gm = GameManager()
        script = []
        while not gm.get_state().game_over:
            st = gm.get_state()
            move = rng.choice(gm.get_valid_moves())
            script.append((st.current_player, move))
            ns = gm.play_move(move, st.current_player)
            if (ns.pass_history and ns.pass_history[-1]["player"] == BLACK
                    and ns.pass_history[-1]["move_number"] == ns.move_number):
                st = gm.get_state()
                move = rng.choice(gm.get_valid_moves())
                script.append((st.current_player, move))
                ns2 = gm.play_move(move, st.current_player)
                if not ns2.game_over and ns2.current_player == BLACK:
                    return script
                break
    raise AssertionError("no suitable scripted game found")


def test_human_pass_message_survives_the_ais_extra_move(app):
    """The AI moves twice after the human's pass; the explanation must stay
    on screen until the human moves again."""
    script = _scripted_game_with_human_pass()
    white_moves = iter([m for p, m in script if p == WHITE])
    agent = Agent(ALGORITHMS["Easy"], lambda board, player: next(white_moves), "test")
    c = GameController(agent_loader=lambda d: agent, ai_delay_ms=0)
    c.start_match(ai(BLACK))
    for player, move in script[:-1]:
        if player == BLACK:
            assert c.human_move(*move)
            wait_until(lambda: c.can_human_move or not c.active, 5)
    assert wait_until(lambda: c.state.move_number == len(script), 5)
    assert c.state.current_player == BLACK and c.can_human_move
    assert "You (Black) have no legal moves" in c.notice
    # the next human move clears it
    c.human_move(*c.manager.get_valid_moves()[0])
    assert "You (Black) have no legal moves" not in c.notice
    c.leave_match()
    c._pool.waitForDone(3000)


def test_rejected_click_message_does_not_survive_a_restart(app):
    from interface.gui import MainWindow
    w = MainWindow(controller=GameController(ai_delay_ms=0))
    w.show()
    w._start_match(pvp())
    w.game.board.cell_clicked.emit(0, 0)          # illegal opening move
    assert w.game.notice.text() != ""
    w.controller.restart()
    assert w.game.notice.text() == "" and not w.game.notice.isVisible()
    w.close()


def test_restart_does_not_wait_for_a_stale_search(app):
    """A search that was running at Restart cannot be cancelled, but the new
    match's search must start at once, not queue behind it."""
    started = []

    def slow(board, player):
        started.append(time.time())
        time.sleep(1.0)
        from algorithms.greedy.greedy import get_best_move
        return get_best_move(board, player)

    agent = Agent(ALGORITHMS["Easy"], slow, "test")
    c = GameController(agent_loader=lambda d: agent, ai_delay_ms=0)
    c.start_match(ai(WHITE))                      # AI (Black) opens
    assert wait_until(lambda: len(started) == 1, 3)
    c.restart()
    assert wait_until(lambda: len(started) == 2, 0.5)   # not after the old 1 s
    c.leave_match()
    c._pool.waitForDone(5000)


@pytest.mark.parametrize("black, white, word", [(20, 18, "discs"), (20, 19, "disc")])
def test_result_text_uses_singular_for_one_disc(ctl, black, white, word):
    ctl.start_match(pvp())
    # Fake a finished state through the engine's own snapshot machinery.
    state = ctl.manager._state
    state.board = [[0] * 8 for _ in range(8)]
    for i in range(black):
        state.board[i // 8][i % 8] = BLACK
    for i in range(white):
        state.board[7 - i // 8][7 - i % 8] = WHITE
    state.game_over = True
    state.winner = BLACK
    detail = ctl.result().detail
    expected = "1 disc ahead" if word == "disc" else "2 discs ahead"
    assert expected in detail


# ---- dialogs and the pause flow (previously untested) ----------------------
def test_pause_dialog_buttons_set_the_choice(app):
    from PySide6.QtWidgets import QPushButton
    from interface.dialogs.pause_dialog import MENU, RESTART, RESUME, PauseDialog
    for index, expected in enumerate((RESUME, RESTART, MENU)):
        dialog = PauseDialog()
        assert dialog.choice == RESUME                      # Esc / close = resume
        buttons = dialog.findChildren(QPushButton)
        assert [b.text() for b in buttons][index].startswith(
            ("Resume", "Restart", "Return")[index])
        buttons[index].click()
        assert dialog.choice == expected and dialog.result() == dialog.DialogCode.Accepted


def test_settings_dialog_toggles_write_to_settings(app):
    from interface.dialogs.settings_dialog import SettingsDialog
    from interface.settings import Settings
    settings = Settings()
    seen = []
    settings.changed.connect(lambda: seen.append(1))
    dialog = SettingsDialog(settings)
    assert set(dialog.toggles) == {"show_legal_moves", "show_coordinates", "sound_enabled"}
    dialog.toggles["show_legal_moves"].setChecked(False)
    dialog.toggles["sound_enabled"].setChecked(True)
    assert settings.show_legal_moves is False and settings.sound_enabled is True
    assert len(seen) == 2


def test_how_to_play_dialog_returns_accept_only_for_lets_play(app):
    from PySide6.QtWidgets import QPushButton
    from interface.dialogs.how_to_play import STEPS, HowToPlayDialog
    assert len(STEPS) == 4
    for text, accepted in (("Close", False), ("Let's Play", True)):
        dialog = HowToPlayDialog()
        button = next(b for b in dialog.findChildren(QPushButton) if b.text().startswith(text))
        button.click()
        assert (dialog.result() == dialog.DialogCode.Accepted) is accepted


@pytest.mark.parametrize("choice", ["resume", "restart", "menu"])
def test_window_pause_flow(app, monkeypatch, choice):
    from interface.dialogs import pause_dialog
    from interface.gui import MainWindow

    def fake_exec(self):
        self.choice = choice
        return 1

    monkeypatch.setattr(pause_dialog.PauseDialog, "exec", fake_exec)
    w = MainWindow(controller=GameController(ai_delay_ms=0))
    w.show()
    w._start_match(pvp())
    w.controller.human_move(*w.controller.manager.get_valid_moves()[0])
    w._open_pause()
    if choice == "resume":
        assert not w.controller.paused and w.controller.state.move_number == 1
    elif choice == "restart":
        assert not w.controller.paused and w.controller.state.move_number == 0
        assert w.stack.currentWidget() is w.game
    else:
        assert not w.controller.active and w.stack.currentWidget() is w.menu
    w.close()


def test_window_shows_results_after_a_finished_match(app):
    from interface.gui import MainWindow
    w = MainWindow(controller=GameController(ai_delay_ms=0))
    w.show()
    w._start_match(pvp())
    rng = random.Random(5)
    while w.controller.active:
        w.controller.human_move(*rng.choice(w.controller.manager.get_valid_moves()))
    assert wait_until(lambda: w.stack.currentWidget() is w.results, 3)
    score = w.controller.manager.get_score()
    assert w.results.cells[BLACK][2].text() == str(score[BLACK])
    assert w.results.cells[WHITE][2].text() == str(score[WHITE])
    w.close()
