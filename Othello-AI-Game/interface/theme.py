"""Colours and the global stylesheet (dark navy, emerald accent, green board)."""

BG = "#0E1527"
NAV_BORDER = "#18223A"
CARD = "#152036"
CARD_BORDER = "#223149"
SEL_BG = "#12392B"
SEL_BORDER = "#1FC48F"
ACCENT = "#0FE6A9"
ACCENT_HOVER = "#3CF0BC"
ACCENT_TEXT = "#06301F"
TEXT = "#F4F7FB"
MUTED = "#98A5BA"
DIM = "#5F6C84"
MODAL = "#1B2740"
MODAL_BORDER = "#2C3B58"
WARN = "#F5C26B"

BOARD_FRAME = "#0E4D2B"
CELL_A = "#1B8446"
CELL_B = "#187C41"
GRID = "#0D5A2E"
LEGAL_DOT = "#52E3A0"

FONT = '"Inter", "Segoe UI", "SF Pro Text", "Helvetica Neue", Arial, sans-serif'

_TOKENS = {
    "@FONT": FONT, "@BG": BG, "@NAVB": NAV_BORDER, "@CARDB": CARD_BORDER,
    "@CARD": CARD, "@SELBG": SEL_BG, "@SELB": SEL_BORDER, "@ACCH": ACCENT_HOVER,
    "@ACCT": ACCENT_TEXT, "@ACC": ACCENT, "@TEXT": TEXT, "@MUTED": MUTED,
    "@DIM": DIM, "@MODALB": MODAL_BORDER, "@MODAL": MODAL, "@WARN": WARN,
}

_QSS = """
* { font-family: @FONT; color: @TEXT; }
QMainWindow, QWidget#root, QStackedWidget, QDialog { background: @BG; }
QWidget#page { background: @BG; }
QFrame#navbar { background: @BG; border: none; border-bottom: 1px solid @NAVB; }
QLabel { background: transparent; }
QLabel:disabled { color: @DIM; }
QLabel#logo { font-size: 26px; font-weight: 700; }
QLabel#badge { background: #123B2B; color: @ACC; border-radius: 6px;
               padding: 2px 8px; font-size: 12px; font-weight: 700; }
QLabel#eyebrow { color: @ACC; font-size: 11px; font-weight: 700; letter-spacing: 1px; }
QLabel#h1 { font-size: 56px; font-weight: 700; }
QLabel#h2 { font-size: 38px; font-weight: 700; }
QLabel#h3 { font-size: 20px; font-weight: 700; }
QLabel#h4 { font-size: 16px; font-weight: 700; }
QLabel#muted { color: @MUTED; font-size: 15px; }
QLabel#small { color: @MUTED; font-size: 12px; }
QLabel#tiny { color: @DIM; font-size: 11px; letter-spacing: 1px; }
QLabel#accent { color: @ACC; font-size: 12px; font-weight: 700; }
QLabel#notice { color: @WARN; font-size: 13px; font-weight: 600; }
QLabel#num { color: @ACC; font-size: 12px; font-weight: 700; }
QLabel#big { font-size: 46px; font-weight: 700; }
QLabel#bigscore { font-size: 60px; font-weight: 700; }
QLabel#pill { background: #172238; border-radius: 8px; padding: 6px 14px;
              color: @MUTED; font-size: 12px; }
QLabel#tag { background: #1F2D47; border-radius: 7px; padding: 3px 10px;
             color: @MUTED; font-size: 11px; font-weight: 700; }
QLabel#tag[state="ok"] { background: #123B2B; color: @ACC; }
QLabel#iconbox { background: #123B2B; color: @ACC; border-radius: 22px;
                 font-size: 40px; font-weight: 700; }

QPushButton { font-size: 15px; }
QPushButton#primary { background: @ACC; color: @ACCT; border: none; border-radius: 12px;
                      font-weight: 700; padding: 0 24px; min-height: 52px; }
QPushButton#primary:hover { background: @ACCH; }
QPushButton#primary:disabled { background: #25324A; color: @DIM; }
QPushButton#secondary { background: #172238; border: 1px solid @CARDB; border-radius: 12px;
                        font-weight: 700; padding: 0 24px; min-height: 52px; }
QPushButton#secondary:hover { background: #1C2B47; border-color: #34476A; }
QPushButton#small { background: #172238; border: 1px solid @CARDB; border-radius: 10px;
                    font-size: 13px; font-weight: 600; padding: 0 18px; min-height: 40px; }
QPushButton#small:hover { background: #1C2B47; border-color: #34476A; }
QPushButton#link { background: transparent; border: none; font-size: 14px;
                   font-weight: 600; padding: 4px 0; }
QPushButton#link:hover { color: @ACC; }
QPushButton#nav { background: transparent; border: none; color: @MUTED; font-size: 14px;
                  font-weight: 500; padding: 6px 12px; }
QPushButton#nav:hover { color: @TEXT; }
QPushButton#nav[active="true"] { color: @ACC; }
QPushButton#close { background: transparent; border: none; color: @MUTED;
                    font-size: 13px; font-weight: 600; }
QPushButton#close:hover { color: @TEXT; }

QFrame#card { background: @CARD; border: 1px solid @CARDB; border-radius: 16px; }
QFrame#card[selected="true"] { background: @SELBG; border: 1px solid @SELB; }
QFrame#card[active="true"] { background: @SELBG; border: 1px solid @SELB; }
QFrame#card:disabled { background: #111A2C; border: 1px dashed #26324A; }
QFrame#row { background: transparent; border: none; }
QFrame#modalCard { background: @MODAL; border: 1px solid @MODALB; border-radius: 22px; }
QFrame#modalCard QPushButton#secondary { background: #213253; }
QFrame#modalCard QPushButton#secondary:hover { background: #28406B; }
QToolTip { background: @CARD; color: @TEXT; border: 1px solid @CARDB; }
QMessageBox { background: @MODAL; }
"""


def build_stylesheet() -> str:
    qss = _QSS
    for token in sorted(_TOKENS, key=len, reverse=True):
        qss = qss.replace(token, _TOKENS[token])
    return qss


STYLESHEET = build_stylesheet()
