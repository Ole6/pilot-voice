"""Visual system: a cockpit printer housing that prints the configuration on a strip of thermal paper."""
from PySide6.QtGui import QColor, QFont, QFontDatabase

from .. import system

# housing (matte cockpit grey)
HOUSING = QColor("#2A2D2B")
HOUSING_EDGE = QColor("#1A1C1B")
KEY_FACE = QColor("#323633")
KEY_FACE_HOVER = QColor("#3B403C")
KEY_DOWN = QColor("#1E201F")
SLOT = QColor("#0E0F0E")
ON_HOUSING = QColor("#E9E6DC")          # legends printed on the housing
ON_HOUSING_SOFT = QColor("#9C9E97")

# thermal paper: two inks only
PAPER = QColor("#F2F0E9")
INK = QColor("#1C1E1D")
INK_SOFT = QColor("#62645F")             # same ink, lighter strike (5.2:1 on paper)
HAIRLINE = QColor("#C9C6BB")
PAPER_HOVER = QColor("#E4E1D7")

# the only two signals
AMBER = QColor("#E0A100")                # transmitting / live level / focus
ERRATA = QColor("#C8322B")               # problems (stamp on paper)
ERRATA_ON_HOUSING = QColor("#EE6B62")    # same signal, readable on the dark housing (4.6:1)

FAMILY = "Red Hat Mono"


def load_fonts():
    QFontDatabase.addApplicationFont(system.resource("fonts/RedHatMono.ttf"))


def dark_caption(widget):
    """paint the Windows title bar in the housing colour (Windows 11; ignored elsewhere)"""
    try:
        import ctypes
        hwnd = int(widget.winId()); dwm = ctypes.windll.dwmapi
        def rgb(c): return ctypes.c_int(c.red() | (c.green() << 8) | (c.blue() << 16))
        on = ctypes.c_int(1)
        dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(on), 4)                 # immersive dark mode
        dwm.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(rgb(HOUSING)), 4)       # caption colour
        dwm.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(rgb(ON_HOUSING)), 4)    # caption text
        dwm.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(rgb(HOUSING_EDGE)), 4)  # border
    except Exception:
        pass


def reduced_motion():
    """Windows 'Show animations' switched off"""
    try:
        import ctypes
        v = ctypes.c_int(1); ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(v), 0)
        return not v.value
    except Exception:
        return False


def stylesheet():
    return STYLE % {"arrow": system.resource("arrow.png").replace("\\", "/")}


def font(size=10, weight=QFont.Weight.Normal, spacing=0.0, caps=True):
    f = QFont(FAMILY)
    f.setPixelSize(size)
    f.setWeight(weight)
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    if spacing: f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
    if caps: f.setCapitalization(QFont.Capitalization.AllUppercase)
    return f


STYLE = """
* { font-family: "Red Hat Mono"; }
QToolTip { background: #F2F0E9; color: #1C1E1D; border: 1px solid #1C1E1D; padding: 4px 6px; font-size: 11px; }
QComboBox {
    background: transparent; color: #1C1E1D; border: 1px solid #1C1E1D; border-radius: 0;
    padding: 4px 26px 4px 8px; font-size: 12px; min-height: 18px;
}
QComboBox:hover { background: #E4E1D7; }
QComboBox:focus { border: 2px solid #E0A100; padding: 3px 25px 3px 7px; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox::down-arrow { image: url(%(arrow)s); width: 9px; height: 6px; }
QComboBox QAbstractItemView {
    background: #F2F0E9; color: #1C1E1D; border: 1px solid #1C1E1D; outline: 0;
    selection-background-color: #1C1E1D; selection-color: #F2F0E9; font-size: 12px; padding: 2px;
}
QScrollBar:vertical { background: #F2F0E9; width: 8px; margin: 0; }
QScrollBar::handle:vertical { background: #62645F; min-height: 24px; margin: 0 2px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: #F2F0E9; border-left: 1px solid #C9C6BB; }
QMenu { background: #F2F0E9; color: #1C1E1D; border: 1px solid #1C1E1D; padding: 4px 0; font-size: 12px; }
QMenu::item { padding: 6px 22px 6px 26px; }
QMenu::item:selected { background: #1C1E1D; color: #F2F0E9; }
QMenu::separator { height: 1px; background: #C9C6BB; margin: 4px 10px; }
QMenu::indicator { width: 10px; height: 10px; left: 9px; }
QMenu::indicator:checked { background: #1C1E1D; }
"""
