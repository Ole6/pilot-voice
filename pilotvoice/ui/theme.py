"""Pilot Voice look: a native Windows 11 app in dark mode (Fluent).

Layers: window background, cards one step lighter, controls on the cards. One accent (Windows' own
default light blue on dark), semantic colours only in info bars. Type is the Windows system face.
"""
import os

from PySide6.QtGui import QColor, QFont, QFontDatabase

from .. import system

# surfaces
BG = QColor("#202020")             # window
CARD = QColor("#2B2B2B")           # cards
CARD_STROKE = QColor("#1D1D1D")
CARD_HOVER = QColor("#323232")
CONTROL = QColor("#2D2D2D")        # buttons, combo boxes
CONTROL_HOVER = QColor("#323232")
CONTROL_DOWN = QColor("#272727")
CONTROL_STROKE = QColor("#3A3A3A")
SUBTLE = QColor("#1F1F1F")         # sunken containers (segmented control)
TRACK = QColor("#5A5A5A")          # slider and meter tracks
DIVIDER = QColor("#363636")

# text
TEXT = QColor("#FFFFFF")
TEXT_2 = QColor("#C5C5C5")         # secondary
TEXT_3 = QColor("#9D9D9D")         # captions
TEXT_DISABLED = QColor("#6E6E6E")

# accent and states
ACCENT = QColor("#60CDFF")
ACCENT_HOVER = QColor("#5ABBE8")
ON_ACCENT = QColor("#000000")
SUCCESS = QColor("#6CCB5F")
WARNING = QColor("#FCE100")
ERROR = QColor("#FF99A4")
INFO_BG = {"info": QColor("#2B2B2B"), "success": QColor("#393D1B"), "warn": QColor("#433519"), "error": QColor("#442726")}

RADIUS = 4          # controls
RADIUS_CARD = 8

FAMILY = "Segoe UI"
ICONS = "Segoe Fluent Icons"


def load_fonts():
    """Segoe UI Variable (Windows 11) when present, Segoe UI otherwise; icons from Fluent or MDL2"""
    global FAMILY, ICONS
    fams = set(QFontDatabase.families())
    for f in ("Segoe UI Variable Text", "Segoe UI Variable", "Segoe UI"):
        if f in fams: FAMILY = f; break
    ICONS = "Segoe Fluent Icons" if "Segoe Fluent Icons" in fams else "Segoe MDL2 Assets"


def font(size=14, weight=QFont.Weight.Normal):
    f = QFont(FAMILY); f.setPixelSize(size); f.setWeight(weight)
    return f


def icon_font(size=16):
    f = QFont(ICONS); f.setPixelSize(size); return f


# Fluent icon code points (same in Segoe MDL2 Assets)
I_PIN, I_PINNED = "", ""
I_INFO, I_WARN, I_ERROR, I_OK = "", "", "", ""
I_CHECK_CIRCLE = ""


def dark_caption(widget):
    """dark Windows title bar in the window colour (Windows 11; ignored elsewhere)"""
    try:
        import ctypes
        hwnd = int(widget.winId()); dwm = ctypes.windll.dwmapi
        def rgb(c): return ctypes.c_int(c.red() | (c.green() << 8) | (c.blue() << 16))
        on = ctypes.c_int(1)
        dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(on), 4)            # immersive dark mode
        dwm.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(rgb(BG)), 4)       # caption colour
        dwm.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(rgb(TEXT)), 4)     # caption text
    except Exception:
        pass


def reduced_motion():
    """Windows 'Animation effects' switched off"""
    try:
        import ctypes
        v = ctypes.c_int(1); ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(v), 0)
        return not v.value
    except Exception:
        return False


STYLE = """
QWidget { color: #FFFFFF; }
QToolTip { background: #2C2C2C; color: #FFFFFF; border: 1px solid #3C3C3C; padding: 5px 8px; }

QPushButton { background: #2D2D2D; color: #FFFFFF; border: 1px solid #3A3A3A; border-bottom-color: #464646;
              border-radius: 4px; padding: 5px 14px; min-height: 22px; }
QPushButton:hover { background: #323232; }
QPushButton:pressed { background: #272727; color: #C5C5C5; border-color: #333333; }
QPushButton:disabled { background: #2A2A2A; color: #6E6E6E; border-color: #333333; }
QPushButton:focus { border: 2px solid #FFFFFF; padding: 4px 13px; }
QPushButton#accent { background: #60CDFF; color: #000000; border: 1px solid #6AD2FF; border-bottom-color: #4FA8D1; }
QPushButton#accent:hover { background: #5ABBE8; }
QPushButton#accent:pressed { background: #4FA8D1; color: #1B3A4A; }
QPushButton#accent:disabled { background: #434343; color: #A0A0A0; border-color: #434343; }
QPushButton#accent:focus { border: 2px solid #FFFFFF; padding: 4px 13px; }
QPushButton#link { background: transparent; border: 1px solid transparent; color: #60CDFF; padding: 5px 6px; }
QPushButton#link:hover { background: #2F2F2F; }
QPushButton#link:focus { border: 2px solid #FFFFFF; padding: 4px 5px; }

QComboBox { background: #2D2D2D; color: #FFFFFF; border: 1px solid #3A3A3A; border-bottom-color: #464646;
            border-radius: 4px; padding: 5px 30px 5px 11px; min-height: 22px; }
QComboBox:hover { background: #323232; }
QComboBox:focus { border: 2px solid #FFFFFF; padding: 4px 29px 4px 10px; }
QComboBox:disabled { color: #6E6E6E; }
QComboBox::drop-down { border: none; width: 30px; }
QComboBox::down-arrow { image: url("%(chevron)s"); width: 12px; height: 12px; }
QComboBox QAbstractItemView { background: #2C2C2C; color: #FFFFFF; border: 1px solid #3C3C3C; outline: 0; padding: 4px;
                              selection-background-color: #383838; selection-color: #FFFFFF; }
QComboBox QAbstractItemView::item { min-height: 32px; padding: 0 8px; }

QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px 2px 2px 0; }
QScrollBar::handle:vertical { background: #5C5C5C; min-height: 30px; border-radius: 3px; margin: 0 2px; }
QScrollBar::handle:vertical:hover { background: #8A8A8A; margin: 0 1px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }

QMenu { background: #2C2C2C; color: #FFFFFF; border: 1px solid #3C3C3C; padding: 4px; }
QMenu::item { padding: 7px 28px 7px 28px; }
QMenu::item:selected { background: #383838; }
QMenu::separator { height: 1px; background: #3A3A3A; margin: 4px 0; }
"""


def stylesheet():
    return STYLE % {"chevron": system.resource("chevron.png").replace(os.sep, "/")}
