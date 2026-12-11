# GUI Documentation — Othello AI Game

Developer documentation for the graphical interface in `interface/`. It describes
this project's implementation: real classes, signals and call paths. For the rules,
the engine and the AI algorithms see the [root README](../README.md).

## Table of contents

1. [GUI overview](#1-gui-overview)
2. [GUI architecture](#2-gui-architecture)
3. [GUI directory structure](#3-gui-directory-structure)
4. [Main components](#4-main-components)
5. [Main menu](#5-main-menu)
6. [Game setup screen](#6-game-setup-screen)
7. [Game screen](#7-game-screen)
8. [Board widget](#8-board-widget)
9. [Player cards](#9-player-cards)
10. [Move history component](#10-move-history-component)
11. [Results screen](#11-results-screen)
12. [Pause dialog](#12-pause-dialog)
13. [Settings dialog](#13-settings-dialog)
14. [How-to-play dialog](#14-how-to-play-dialog)
15. [AI information screen](#15-ai-information-screen)
16. [GameController responsibilities](#16-gamecontroller-responsibilities)
17. [Communication with the Game Manager](#17-communication-with-the-game-manager)
18. [Communication with the AI adapter](#18-communication-with-the-ai-adapter)
19. [AI worker and threading](#19-ai-worker-and-threading)
20. [GUI event flow](#20-gui-event-flow)
21. [Board update and rendering](#21-board-update-and-rendering)
22. [Turn management and pass handling](#22-turn-management-and-pass-handling)
23. [Error handling](#23-error-handling)
24. [Settings and theme](#24-settings-and-theme)
25. [Launching the GUI](#25-launching-the-gui)
26. [Testing the GUI](#26-testing-the-gui)
27. [Dependencies and implementation details](#27-dependencies-and-implementation-details)
28. [Limitations and future improvements](#28-limitations-and-future-improvements)

---

## 1. GUI overview

A PySide6 (Qt 6) desktop interface. One `MainWindow` hosts a navigation bar and a
`QStackedWidget` with five screens. Three modal dialogs (pause, settings, how to
play) open on top of it.

Guiding rules of the design:

- **The GUI contains no Othello rules.** Everything it shows (board, legal-move dots,
  scores, history, winner) is read from the engine through `GameController`.
- **The controller is the only GUI code that talks to `GameManager`.**
- **The adapter is the only GUI code that imports AI algorithms.**
- **The AI never runs on the GUI thread.**

## 2. GUI architecture

```mermaid
flowchart TD
    subgraph Qt GUI thread
        MW["MainWindow (gui.py)"]
        SCR["Screens: MainMenu, GameSetup,<br/>Game, AIInformation, Results"]
        DLG["Dialogs: Pause, Settings, HowToPlay"]
        CMP["Components: BoardWidget, PlayerCard,<br/>MoveHistory, common widgets"]
        CTL["GameController (controller.py)"]
        SET["Settings (settings.py)"]
    end
    GM["game.GameManager"]
    AD["ai_adapter.py"]
    WK["AIWorker (QRunnable)<br/>worker thread"]
    AL["algorithms.*.get_best_move"]

    MW --> SCR
    MW --> DLG
    SCR --> CMP
    SCR -->|"calls"| CTL
    CTL -->|"signals"| SCR
    CTL -->|"signals"| MW
    SCR --> SET
    CTL -->|"play_move, get_state, ..."| GM
    CTL -->|"load_agent"| AD
    CTL -->|"starts"| WK
    WK --> AL
    WK -.->|"finished / failed signals"| CTL
    AD -.->|"imports"| AL
```

Data flows **down** as method calls (`controller.human_move(...)`) and **up** as Qt
signals (`state_changed`, `match_finished`, ...). Screens never modify engine state.

## 3. GUI directory structure

```text
interface/
├── __init__.py
├── gui.py                    # NavBar, MainWindow, run()
├── controller.py             # GameController, GameConfig, PlayerInfo, MatchResult, format_move
├── ai_adapter.py             # AlgorithmInfo, Agent, AgentStatus, ALGORITHMS, describe(), load_agent()
├── ai_worker.py              # WorkerSignals, AIWorker
├── settings.py               # Settings
├── theme.py                  # colour constants, STYLESHEET
├── screens/
│   ├── main_menu.py          # MainMenuScreen
│   ├── game_setup.py         # GameSetupScreen
│   ├── game_screen.py        # GameScreen
│   ├── results_screen.py     # ResultsScreen
│   └── ai_information.py     # AIInformationScreen
├── dialogs/
│   ├── base.py               # ModalDialog
│   ├── pause_dialog.py       # PauseDialog, RESUME / RESTART / MENU
│   ├── settings_dialog.py    # SettingsDialog
│   └── how_to_play.py        # HowToPlayDialog
└── components/
    ├── board_widget.py       # BoardWidget
    ├── common.py             # label, paint_disc, DiscIcon, ClickableCard,
    │                         #   ToggleSwitch, RatioBar, KeyValueRow, vbox, hbox, repolish
    ├── player_card.py        # PlayerCard
    └── move_history.py       # MoveHistory
```

## 4. Main components

| Class / module | Responsibility |
|---|---|
| `MainWindow` (`gui.py`) | Creates the controller, settings and all screens; navigation; opens dialogs; shows the results screen when a match finishes; handles `Esc` and window close. |
| `NavBar` | Logo, "Main menu" and "AI information" buttons, a status pill ("Welcome", "New game", "In play", "Paused", "Match complete", "AI guide"). |
| `GameController` | Match lifecycle, player identities, AI scheduling, read-only views of the engine for the GUI (see section 16). |
| `AIWorker` | Runs one AI search on a worker thread with a copy of the board. |
| `ai_adapter` | Maps Easy/Medium/Hard to an algorithm module and reports availability. |
| `Settings` | Three boolean options and the optional "disc placed" sound. |
| `theme` | Colour constants and the global Qt stylesheet. |

## 5. Main menu

`MainMenuScreen` shows the title, tagline and a decorative tilted `BoardWidget`
(`tilt=4.0`) with the opening position from `game.create_board()`.

Signals: `play`, `how_to_play`, `ai_info`, `settings`, `exit_app`. `MainWindow` connects
them to `show_setup`, `_how_to_play`, `show_ai_info`, `_open_settings` and `close`.

## 6. Game setup screen

`GameSetupScreen` collects the match options and emits `start_requested(GameConfig)`.

| Section | State attribute | Values |
|---|---|---|
| 01 Game mode | `mode` | `MODE_AI` ("Human vs AI") or `MODE_PVP` ("Human vs Human") |
| 02 AI difficulty | `difficulty` | `"Easy"`, `"Medium"`, `"Hard"` (disabled in Human vs Human) |
| 03 Player colour | `color` | `BLACK` or `WHITE` (the human's colour; in Human vs Human, Player 1's colour) |

`refresh()` re-reads availability with `ai_adapter.describe()` for every difficulty:
an unavailable algorithm shows an "UNAVAILABLE" tag with the reason as tooltip, and if
the selected difficulty becomes unavailable the first available one is selected. The
"Your match" panel shows the chosen mode, difficulty, algorithm, search-depth label and
who moves first. Black always moves first, so choosing White in Human vs AI means the
AI opens. `config()` returns `GameConfig(mode, color, difficulty or None)`.

## 7. Game screen

`GameScreen` has three columns:

- **Left**: two `PlayerCard`s (Black and White) and a strategy tip.
- **Centre**: headline ("Your turn. Make it count." / "AI is thinking..."), move label,
  notice line (pass and illegal-move messages), and the `BoardWidget`.
- **Right**: match overview (status, turn tag, `RatioBar`, disc counts, move number,
  algorithm), the `MoveHistory` card, and **Pause** / **Restart** buttons.

It listens to the controller signals `state_changed`, `thinking_changed`, `rejected`
and `move_played`, and to `Settings.changed`. A 380 ms `QTimer` animates the "thinking"
dots while the AI works. `_on_cell(row, col)` forwards board clicks to
`controller.human_move(row, col)`.

## 8. Board widget

`BoardWidget` is pure drawing (`paintEvent` with `QPainter`). It knows nothing about
Othello rules.

| Method / signal | Purpose |
|---|---|
| `set_position(board, legal_moves=(), last_move=None)` | Receive what to draw; calls `update()` |
| `set_options(show_legal, show_coords)` | Legal-move dots and A-H / 1-8 coordinates |
| `set_interactive(value)` | Enable hover and clicks |
| `cell_clicked(row, col)` | Emitted on a left click on a cell |
| `_layout()`, `_cell_at(pos)` | Geometry; map a pixel to `(row, col)` (tested) |

Row 0 is the top row, column 0 the left column, matching the engine (`(0, 0)` = A1).
The last move gets a white outline; legal moves get a small dot; the hovered legal
square is tinted.

## 9. Player cards

`PlayerCard(color)` shows a `DiscIcon`, name, subtitle ("Black discs"), a large disc
count, an optional detail line (for the AI: "Hard · Alpha-Beta Pruning") and a status
line. `update_card(color, name, subtitle, count, detail, status, active, status_accent)`
is called by `GameScreen.refresh()`; `active` highlights the card of the side to move.
Names come from `GameController.players()` ("You" / "AI Opponent" or "Player 1" /
"Player 2").

## 10. Move history component

`MoveHistory` shows the **last five events**, newest first, as rows of
`(number, player name, position, flips)`; passes appear as `—`, `Pass`. A footer reads
"Last: AI Opponent played C4 · 4 flipped". `GameScreen.refresh()` builds the rows from
`GameController.timeline()`, which merges the engine's `move_history` and
`pass_history` sorted by `(move_number, is_pass)`. Positions are formatted by
`format_move((row, col))` → e.g. `(3, 2)` → `"C4"`.

## 11. Results screen

`ResultsScreen.show_result(MatchResult)` fills the title ("Victory." / "Defeat." /
"Draw." / "Player N wins."), explanatory text (including the disc margin), the final
score of both colours, a ratio bar, the algorithm or mode line and the total number of
moves. Buttons emit `play_again`, `new_game`, `main_menu`.

`MatchResult` is built by `GameController.result()` from the engine's final state, so
the score and winner are the engine's, not recomputed by the GUI.

`MainWindow._on_finished` waits 900 ms (so the last disc is visible) and then
`_show_results(match_id)` switches to the results screen, but only if the match id is
still current and the game screen is still showing.

## 12. Pause dialog

`PauseDialog` offers **Resume Game**, **Restart Game** and **Return to Main Menu**.
After `exec()`, `dialog.choice` is `RESUME` (also for `Esc`), `RESTART` or `MENU`.

`MainWindow._open_pause()` calls `controller.pause()`, runs the dialog, then calls
`controller.restart()`, `show_menu()` or `controller.resume()`. `Esc` on the game
screen and the nav-bar buttons during a match also open it.

## 13. Settings dialog

`SettingsDialog(settings)` has three `ToggleSwitch`es defined in `OPTIONS`:
`show_legal_moves`, `show_coordinates`, `sound_enabled`. Each toggle calls
`settings.set(attr, value)`, which emits `Settings.changed`; `GameScreen` listens and
refreshes immediately.

## 14. How-to-play dialog

`HowToPlayDialog` shows the four steps in `STEPS` (take your turn, make a capture,
flip the line, control the board). "Close" rejects the dialog; "Let's Play →" accepts
it, and `MainWindow._how_to_play` then opens the setup screen.

## 15. AI information screen

`AIInformationScreen` shows one card per difficulty with the algorithm name,
description (`ALGORITHMS[...].description`), three bullet points (`BULLETS`), status
(Available / Unavailable, with the reason) and the search-depth label
(`Agent.depth_label`: "Immediate move only", "4 plies", "5 plies"). `refresh()`
rebuilds the cards from `describe()` every time the screen is shown, so the screen
always reflects what can really be loaded. The "Choose Your Challenge" button emits
`choose_challenge`.

## 16. GameController responsibilities

`GameController(QObject)` in `controller.py`. Constructor:
`GameController(agent_loader=load_agent, ai_delay_ms=350, parent=None)`. Tests inject a
different `agent_loader` and `ai_delay_ms=0`.

**Public types**

| Type | Fields |
|---|---|
| `GameConfig` (frozen dataclass) | `mode` (`MODE_AI` = `"ai"` / `MODE_PVP` = `"pvp"`), `player_color`, `difficulty` |
| `PlayerInfo` | `color`, `name`, `subtitle`, `is_ai` |
| `MatchResult` | texts for the results screen, `black_score`, `white_score`, `winner`, `total_moves`, ... |

**Signals**

| Signal | Emitted when |
|---|---|
| `state_changed()` | Any change the screens must redraw |
| `thinking_changed(bool)` | AI search starts / ends |
| `move_played(int)` | A move was accepted (argument: the colour that moved) |
| `match_finished()` | The engine reported `game_over` |
| `rejected(str)` | A human click was not a legal move |
| `error(str)` | The AI failed, or the engine rejected an AI move |

**Methods**

| Method | Purpose |
|---|---|
| `start_match(config)` | Validate config, load agent, reset engine, `_advance()`. Raises `ValueError` for an unknown mode, missing difficulty, unavailable algorithm or invalid colour. |
| `restart()` / `leave_match()` | New match with the same config / abandon the match |
| `pause()` / `resume()` | Pause holds an AI move that finished meanwhile until Resume |
| `human_move(row, col)` | Handle a click; returns `True` if the engine accepted the move |
| `is_ai(color)`, `player_name(color)`, `players()` | Colour ↔ Player 1/2 ↔ human/AI mapping |
| `can_human_move`, `hint_moves()` | Input gating and legal-move dots |
| `headline()`, `status_tag()`, `timeline()`, `result()` | Text and data for the screens |
| `state` (property) | `manager.get_state()` snapshot |

Attributes: `active`, `paused`, `thinking`, `notice`, `match_id`, `config`, `manager`.

## 17. Communication with the Game Manager

The controller owns one `GameManager` (`self.manager`) and uses only its public API:

| Controller code | Engine call |
|---|---|
| `start_match` | `manager.reset()` |
| `_play(move, player)` | `manager.play_move(move, player)` (raises `ValueError` on any rejection) |
| `state`, `can_human_move`, `headline()` ... | `manager.get_state()` |
| `hint_moves()` | `manager.get_valid_moves()` |
| `result()`, `GameScreen.refresh()` | `manager.get_score()` |

The controller never changes a board itself. A human click that the engine rejects
raises `ValueError`, which becomes the `rejected` signal; an AI move that the engine
rejects becomes the `error` signal — it is never replaced by another move.

`GameManager` is not thread-safe, so it is only called from the GUI thread; the worker
thread receives a copy made with `game.copy_board`.

## 18. Communication with the AI adapter

`interface/ai_adapter.py` is the single mapping from difficulty to algorithm:

```python
ALGORITHMS = {"Easy":   AlgorithmInfo(..., "Greedy",             "algorithms.greedy.greedy", ...),
              "Medium": AlgorithmInfo(..., "Minimax",            "algorithms.minimax.minimax", ...),
              "Hard":   AlgorithmInfo(..., "Alpha-Beta Pruning", "algorithms.alpha_beta.alpha_beta", ...)}
```

| Function | Returns |
|---|---|
| `describe(difficulty)` | `AgentStatus(agent, reason)`; `.available` is `True` if the module imports and exposes a callable `get_best_move(board, player)` |
| `load_agent(difficulty)` | `Agent` or `None` |
| `is_available(difficulty)`, `unavailable_reason(difficulty)` | Convenience wrappers |

An `Agent` has `info` (`AlgorithmInfo`), `choose_move(board, player)` (the module's
`get_best_move`) and `depth_label` (read from the module's `DEFAULT_DEPTH`, shown as
"N plies"). A module that is missing, fails to import or has the wrong signature makes
that difficulty *unavailable* (with a reason and a log warning) instead of crashing the
GUI. `tests/test_gui.py::test_each_difficulty_loads_its_real_algorithm` verifies that
`choose_move` really is the intended module function.

To add or change an algorithm, edit only `ALGORITHMS`.

## 19. AI worker and threading

`ai_worker.py`:

```python
class WorkerSignals(QObject):
    finished = Signal(int, object, int)   # match_id, move, player
    failed   = Signal(int, str)           # match_id, message

class AIWorker(QRunnable):
    def __init__(self, match_id, board, player, choose_move): ...
    def run(self): ...   # emits finished(...) or failed(...)
```

- `GameController._request_ai` creates an `AIWorker` with `copy_board(state.board)`
  and starts it in the controller's `QThreadPool` (maximum **2** threads: after a
  Restart the new search does not wait behind an old one that cannot be cancelled).
- `AIWorker.setAutoDelete(False)`: the controller keeps the worker in `_workers` until
  its result arrives.
- Signals emitted on the worker thread are delivered to the controller on the GUI
  thread (queued connection), so `_on_ai_result` and `_on_ai_failed` run on the GUI
  thread.
- **Match id.** Every `start_match`, `restart` and `leave_match` calls `_invalidate()`,
  which increments `match_id` and removes queued (not yet started) workers. A result
  whose `match_id` differs from the current one is ignored. An old move that happens
  to be legal in the new match would otherwise be accepted by the engine.
- **Delay.** A valid result is applied after `ai_delay_ms` (350 ms) so the human can
  follow the game; `_apply_pending(match_id)` re-checks the match id and the pause
  state before playing.
- The worker thread never touches `GameManager`.

Python's GIL means the search and the GUI share one core, but the GUI stays
responsive (`test_gui_event_loop_stays_responsive_during_a_real_search`).

## 20. GUI event flow

**Human move (Human vs AI):**

1. Click on the board → `BoardWidget.mousePressEvent` → `cell_clicked(row, col)`.
2. `GameScreen._on_cell` → `GameController.human_move(row, col)`.
3. `can_human_move` is checked (match active, not paused, not thinking, game not over,
   not the AI's colour). Otherwise the click is ignored (`False`).
4. `_play((row, col), player)` → `GameManager.play_move`. `ValueError` → `rejected`
   signal → the notice line shows "That square isn't a legal move."
5. On success: `move_played(player)` (the window plays the sound if enabled) and
   `state_changed()` (the screens redraw), then `_advance()`.
6. `_advance()` ends the match if `game_over`, or starts the AI if
   `is_ai(state.current_player)` (section 19), or waits for the next human click.

**Navigation:** `NavBar` buttons call `_nav_menu` / `_nav_ai`; during a match they open
the pause dialog instead of leaving silently. `show_menu()` and `show_setup()` call
`controller.leave_match()`.

**Restart / Play Again:** `controller.restart()` → `start_match(self.config)`; the
screen's `refresh()` runs on the resulting `state_changed`.

**Window close:** `closeEvent` calls `leave_match()` and waits up to 3 s for the thread
pool.

## 21. Board update and rendering

Because the engine replaces its board on every move, the GUI always re-reads the
state instead of keeping its own copy:

```python
# GameScreen.refresh()  (called on every state_changed)
state = ctl.state                                   # deep copy from GameManager
self.board.set_options(settings.show_legal_moves, settings.show_coordinates)
self.board.set_position(state.board, ctl.hint_moves(), state.last_move)
self.board.set_interactive(ctl.can_human_move)
```

`set_position` stores the board and legal moves and calls `update()`; Qt then calls
`paintEvent`, which draws the frame, cells, discs (`paint_disc` with gradients),
legal-move dots, the last-move outline and the coordinates. Legal-move dots are shown
only on the human's turn (`hint_moves()` is empty otherwise). The player cards,
overview rows, ratio bar and history are refreshed in the same call, so all widgets
show the same snapshot.

## 22. Turn management and pass handling

- Black always moves first (the engine decides). Choosing White in Human vs AI makes the
  AI open: `start_match` ends with `_advance()`, which starts the AI.
- After every accepted move `_advance()` reads `state.current_player`. If a player had
  to pass, the engine already set `current_player` to the player who moves again, so
  the same colour can move twice in a row (a human twice in Human vs Human, or the AI
  twice in Human vs AI).
- `_play` compares `len(pass_history)` before and after `play_move`; each new entry
  produces a notice such as *"You (Black) have no legal moves. Turn passes to AI
  Opponent."*
- The notice stays until a human makes a move (so it is still visible after the AI's
  extra move) or a new match starts.
- Passes appear in the history panel as `—  <player>  Pass`.
- When neither player can move, the engine sets `game_over`; the controller sets
  `active = False` and emits `match_finished`. No pass is recorded for the final
  position.

## 23. Error handling

| Situation | Behaviour |
|---|---|
| PySide6 missing | `main.py` catches `ImportError`, prints an install hint, exits with code 1 |
| `start_match` cannot start (unavailable algorithm, bad config) | `ValueError`; `MainWindow._start_match` shows a `QMessageBox` and stays on the setup screen |
| Algorithm module missing / broken | Adapter reports "unavailable" with a reason; card disabled; no crash |
| Human clicks an illegal square | Engine raises `ValueError` → `rejected` → one-line notice |
| AI raises an exception | `AIWorker` emits `failed`; controller stops thinking and emits `error`; `MainWindow` shows a warning box |
| AI returns `None` or an illegal move | `_apply_pending` converts the engine's `ValueError` into `error`; the move is not replaced |
| Stale AI result (Restart, Main Menu) | Ignored by match id |
| No audio device / backend | `Settings.play_place` catches the exception and switches sound off |

After an AI error the game waits; the headline still reads "AI is thinking…" because it
is derived from "the AI's colour is to move". Use Restart or Main Menu (or Pause and
Resume, which asks the AI again).

## 24. Settings and theme

`Settings(QObject)`: `show_legal_moves = True`, `show_coordinates = True`,
`sound_enabled = False`; `set(name, value)` updates one option and emits `changed`.
`play_place()` lazily creates a `QSoundEffect` playing a short click that is generated
as a WAV file in the system temporary directory (no asset files). Settings live only
in memory; they are not saved between runs.

`theme.py` defines the palette (dark navy background, emerald accent, green board) as
module constants and a Qt stylesheet template. `build_stylesheet()` substitutes the
`@TOKEN` placeholders; `STYLESHEET` is applied in `run()`. Widgets are styled through
`objectName` selectors (for example `QPushButton#primary`, `QFrame#card`) and dynamic
properties (`selected`, `active`, `state`); after changing a property, `repolish()`
forces Qt to re-apply the style. The board and discs are drawn in code with colours
from `theme`.

## 25. Launching the GUI

From the directory that contains `main.py`:

```bash
python -m pip install -r requirements.txt
python main.py
```

`main.py` → `interface.gui.run()` → `QApplication` (Fusion style, stylesheet) →
`MainWindow().show()` → `app.exec()`. The window opens at 1360×840 with a minimum size
of 1180×760.

## 26. Testing the GUI

```bash
python -m pytest tests/test_gui.py -v
```

`tests/conftest.py` sets `QT_QPA_PLATFORM=offscreen`, so the tests run without a
display. `tests/test_gui.py` (49 tests) uses the **real** engine and real algorithms and
covers: adapter loading and error reporting; controller in both modes; every
difficulty answering with a legal move; input blocking while the AI thinks; stale
results after Restart; pause deferring an AI move; passes and notices; restart
latency; results text; full games; event-loop responsiveness during a real search;
window navigation and each difficulty starting; setup and AI-information screens with
an unavailable algorithm; the pause, settings and how-to-play dialogs; the pause flow
(resume / restart / menu); the results screen; and board click → coordinate mapping.

Helper `wait_until(cond, timeout)` pumps the Qt event loop until a condition holds.
Slow or blocking AIs are simulated with a fake `Agent` whose function waits on a
`threading.Event`.

**What this does not prove.** The tests run on Qt's offscreen platform. Painting was
executed and the screens were rendered to images during the audit, but real mouse
input, keyboard focus, a physical window, display scaling and sound output were not
tested. Line coverage of `interface/` is high (controller 93 %, screens 99-100 %,
dialogs 100 %) except `settings.py` (50 %, sound), `board_widget.py` (80 %) and
`gui.py` (84 %).

## 27. Dependencies and implementation details

- **PySide6** (Qt for Python): `QtWidgets` for the UI, `QtCore` for signals, timers
  and `QThreadPool`/`QRunnable`, `QtGui` for painting, and `QtMultimedia` only when
  sound is switched on.
- **Engine imports**: the GUI imports `game` (`BLACK`, `WHITE`, `GameManager`,
  `copy_board`, `create_board`, `BOARD_SIZE`, `EMPTY`) and nothing from `algorithms/`
  except through `ai_adapter`.
- **Fonts**: the stylesheet lists Inter, Segoe UI, SF Pro Text, Helvetica Neue and
  Arial; no font is bundled.
- **Dynamic styling**: cards and tags are re-styled by changing Qt properties and
  calling `repolish`.
- **Timers**: `GameScreen` 380 ms (thinking dots), controller `ai_delay_ms` 350 ms
  (before the AI's move is applied), `MainWindow` 900 ms (before the results screen).

## 28. Limitations and future improvements

Current limitations:

- The move-history panel shows only the last five events (the engine has them all).
- No undo, replay or saved games.
- Minimum window size 1180×760 may exceed small or heavily scaled screens.
- Settings are not persisted.
- An AI search cannot be cancelled; after Restart the old search finishes in the
  background, and closing the window during a long search can delay process exit.
- After an AI error the headline keeps saying "AI is thinking…".
- The board has no keyboard control; there are no move animations.
- Verified only on the offscreen platform (see section 26).

Possible improvements:

- Cancellable searches (stop flag), so Restart and window close are instant.
- A scrollable full move list; undo/redo using the engine's history.
- Persist settings (for example with `QSettings`).
- Responsive layout / smaller minimum size; keyboard navigation of the board.
- Disc-flip animation; bundled font.
- Real-display and cross-platform test runs.
