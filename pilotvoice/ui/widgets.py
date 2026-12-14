"""Fluent building blocks drawn with QPainter: cards, setting rows, toggle switch, segmented choice,
slider, level meter, info bar, selector bar and step indicator."""
from PySide6.QtCore import QEasingCurve, QPointF, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QGridLayout, QHBoxLayout, QLabel, QPushButton, QSizePolicy,
                               QSlider, QVBoxLayout, QWidget)

from . import theme as T


def label(text="", size=14, color=None, weight=QFont.Weight.Normal, wrap=False):
    l = QLabel(text); l.setFont(T.font(size, weight)); l.setWordWrap(wrap)
    l.setStyleSheet("color: %s; background: transparent;" % (color or T.TEXT).name())
    return l


def title(text):    return label(text, 20, weight=QFont.Weight.DemiBold)
def subtitle(text): return label(text, 14, weight=QFont.Weight.DemiBold)
def caption(text, wrap=True): return label(text, 12, T.TEXT_3, wrap=wrap)


def button(text, accent=False, link=False):
    b = QPushButton(text); b.setFont(T.font(14)); b.setCursor(Qt.CursorShape.PointingHandCursor)
    if accent: b.setObjectName("accent")
    if link: b.setObjectName("link")
    return b


def _animate(owner, start, end, on_value, ms=140):
    if T.reduced_motion():
        on_value(end); return None
    a = QVariantAnimation(owner); a.setStartValue(float(start)); a.setEndValue(float(end)); a.setDuration(ms)
    a.setEasingCurve(QEasingCurve.Type.OutCubic); a.valueChanged.connect(on_value)
    a.start(QVariantAnimation.DeletionPolicy.DeleteWhenStopped)
    return a


class Card(QWidget):
    """rounded surface one step above the window"""
    def __init__(self, parent=None, padding=(16, 14, 16, 14), spacing=12):
        super().__init__(parent)
        self.box = QVBoxLayout(self); self.box.setContentsMargins(*padding); self.box.setSpacing(spacing)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(T.CARD_STROKE, 1)); p.setBrush(T.CARD)
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), T.RADIUS_CARD, T.RADIUS_CARD)


class Divider(QWidget):
    def __init__(self):
        super().__init__(); self.setFixedHeight(1)

    def paintEvent(self, _):
        QPainter(self).fillRect(self.rect(), T.DIVIDER)


class SettingRow(QWidget):
    """Windows-settings row: title (and description) on the left, a control on the right"""
    def __init__(self, text, control=None, description=None, icon=None):
        super().__init__()
        row = QHBoxLayout(self); row.setContentsMargins(0, 0, 0, 0); row.setSpacing(14)
        if icon:
            ic = QLabel(icon); ic.setFont(T.icon_font(16)); ic.setFixedWidth(20)
            ic.setStyleSheet("color: %s; background: transparent;" % T.TEXT.name()); row.addWidget(ic)
        col = QVBoxLayout(); col.setSpacing(1)
        self.title = label(text, 14); col.addWidget(self.title)
        self.description = None
        if description:
            self.description = caption(description); col.addWidget(self.description)
        row.addLayout(col, 1)
        if control is not None:
            if isinstance(control, QWidget): row.addWidget(control, 0, Qt.AlignmentFlag.AlignVCenter)
            else: row.addLayout(control)
        self.setMinimumHeight(36)


class ToggleSwitch(QAbstractButton):
    """Windows toggle switch with an On / Off label on its left"""
    def __init__(self, on_text="", off_text="", parent=None):
        super().__init__(parent); self.setCheckable(True); self._pos = 0.0
        self._on_text, self._off_text = on_text, off_text
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFont(T.font(14))
        self.toggled.connect(lambda on: _animate(self, self._pos, 1.0 if on else 0.0, self._set_pos))

    def setChecked(self, on):
        super().setChecked(on); self._pos = 1.0 if on else 0.0; self.update()

    def _set_pos(self, v):
        self._pos = v; self.update()

    def _text_w(self):
        if not (self._on_text or self._off_text): return 0
        fm = self.fontMetrics(); return max(fm.horizontalAdvance(self._on_text), fm.horizontalAdvance(self._off_text)) + 12

    def sizeHint(self):
        return QSize(40 + self._text_w(), 24)

    def enterEvent(self, e): self.update(); super().enterEvent(e)
    def leaveEvent(self, e): self.update(); super().leaveEvent(e)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        tw = self._text_w(); on = self.isChecked(); en = self.isEnabled()
        if tw:
            p.setPen(T.TEXT if en else T.TEXT_DISABLED)
            p.drawText(QRectF(0, 0, tw - 12, self.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                       self._on_text if on else self._off_text)
        r = QRectF(tw + 0.5, (self.height() - 20) / 2 + 0.5, 39, 19)
        hover = self.underMouse() and en
        if on:
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(T.ACCENT_HOVER if hover else T.ACCENT if en else T.TEXT_DISABLED)
        else:
            p.setPen(QPen(T.TEXT_2 if en else T.TEXT_DISABLED, 1)); p.setBrush(QColor("#2F2F2F") if hover else QColor("#272727"))
        p.drawRoundedRect(r, 9.5, 9.5)
        d = 12 if hover else 10
        cx = r.left() + 10 + self._pos * 19
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(T.ON_ACCENT if on else (T.TEXT_2 if en else T.TEXT_DISABLED))
        p.drawEllipse(QPointF(cx, r.center().y()), d / 2, d / 2)
        if self.hasFocus():
            p.setPen(QPen(T.TEXT, 2)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRoundedRect(r.adjusted(-3, -3, 3, 3), 12, 12)


class _Segment(QAbstractButton):
    def __init__(self, text, parent=None):
        super().__init__(parent); self.setText(text); self.setCheckable(True); self.setAccessibleName(text)
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFont(T.font(14)); self.setMinimumHeight(32)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self):
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 28, 32)

    def minimumSizeHint(self):
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 16, 32)

    def enterEvent(self, e): self.update(); super().enterEvent(e)
    def leaveEvent(self, e): self.update(); super().leaveEvent(e)

    def keyPressEvent(self, e):
        grp = self.group()
        if grp and e.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down):
            keys = [k for k in grp.buttons() if k.isEnabled()]
            if self in keys:
                step = -1 if e.key() in (Qt.Key.Key_Left, Qt.Key.Key_Up) else 1
                nxt = keys[(keys.index(self) + step) % len(keys)]; nxt.setFocus(); nxt.click(); return
        super().keyPressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(2, 2, -2, -2); on, en = self.isChecked(), self.isEnabled()
        if on:
            p.setPen(QPen(QColor("#454545"), 1)); p.setBrush(QColor("#3A3A3A") if en else QColor("#2E2E2E"))
            p.drawRoundedRect(r, 4, 4)
            if en:
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(T.ACCENT)
                p.drawRoundedRect(QRectF(r.center().x() - 8, r.bottom() - 3, 16, 3), 1.5, 1.5)
        elif self.underMouse() and en:
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor("#2A2A2A")); p.drawRoundedRect(r, 4, 4)
        p.setPen(T.TEXT if (on and en) else T.TEXT_2 if en else T.TEXT_DISABLED)
        p.drawText(r.adjusted(0, -1, 0, -1), Qt.AlignmentFlag.AlignCenter, self.text())
        if self.hasFocus():
            p.setPen(QPen(T.TEXT, 2)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRoundedRect(r.adjusted(-1, -1, 1, 1), 5, 5)


class Segmented(QWidget):
    """one choice out of a few, all visible (role, aircraft, flight phase, language)"""
    changed = Signal(object)

    def __init__(self, items, columns=None, parent=None):
        super().__init__(parent)
        g = QGridLayout(self); g.setContentsMargins(2, 2, 2, 2); g.setSpacing(0)
        cols = columns or len(items)
        self.group = QButtonGroup(self); self.group.setExclusive(True); self.keys = {}
        for i, (value, text) in enumerate(items):
            k = _Segment(text); self.keys[value] = k; self.group.addButton(k)
            g.addWidget(k, i // cols, i % cols)
            k.clicked.connect(lambda _c=False, v=value: self.changed.emit(v))
        for c in range(cols): g.setColumnStretch(c, 1)

    def set_value(self, value):
        k = self.keys.get(value)
        if k and not k.isChecked(): k.setChecked(True)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor("#3A3A3A"), 1)); p.setBrush(T.SUBTLE)
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 6, 6)


class Slider(QSlider):
    """Fluent slider working on a real value range"""
    STEPS = 200

    def __init__(self, lo, hi, value, parent=None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.lo, self.hi = float(lo), float(hi)
        self.setRange(0, self.STEPS); self.setSingleStep(5); self.setPageStep(20)
        self.setFixedHeight(32); self.setCursor(Qt.CursorShape.PointingHandCursor); self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.set_real(value)

    def real(self):   return self.lo + (self.hi - self.lo) * self.value() / self.STEPS
    def set_real(self, v): self.setValue(round((float(v) - self.lo) / (self.hi - self.lo) * self.STEPS))

    def _x(self, v):  return 10 + (self.width() - 20) * v / self.STEPS

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._drag = True; self._set_from(e.position().x()); e.accept()

    def mouseMoveEvent(self, e):
        if getattr(self, "_drag", False): self._set_from(e.position().x())

    def mouseReleaseEvent(self, e):
        self._drag = False; self.update()

    def _set_from(self, x):
        self.setValue(round(max(0.0, min(1.0, (x - 10) / max(1, self.width() - 20))) * self.STEPS))

    def enterEvent(self, e): self.update(); super().enterEvent(e)
    def leaveEvent(self, e): self.update(); super().leaveEvent(e)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cy = self.height() / 2; x = self._x(self.value()); en = self.isEnabled()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(T.TRACK); p.drawRoundedRect(QRectF(10, cy - 2, self.width() - 20, 4), 2, 2)
        p.setBrush(T.ACCENT if en else T.TEXT_DISABLED); p.drawRoundedRect(QRectF(10, cy - 2, x - 10, 4), 2, 2)
        p.setBrush(QColor("#454545")); p.setPen(QPen(QColor("#3A3A3A"), 1)); p.drawEllipse(QPointF(x, cy), 10, 10)
        inner = 4.5 if getattr(self, "_drag", False) else 7 if self.underMouse() else 6
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(T.ACCENT if en else T.TEXT_DISABLED); p.drawEllipse(QPointF(x, cy), inner, inner)
        if self.hasFocus():
            p.setPen(QPen(T.TEXT, 2)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawEllipse(QPointF(x, cy), 13, 13)


class LevelMeter(QWidget):
    """microphone level: a slim bar with peak hold"""
    def __init__(self, parent=None):
        super().__init__(parent); self.setFixedHeight(12); self._level = 0.0; self._peak = 0.0

    def set_level(self, v):
        v = max(0.0, min(1.0, v)); self._level = v
        self._peak = v if v > self._peak else max(0.0, self._peak - 0.015); self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        r = QRectF(0, (self.height() - 4) / 2, self.width(), 4)
        p.setBrush(T.TRACK); p.drawRoundedRect(r, 2, 2)
        if self._level > 0.01:
            p.setBrush(T.ACCENT); p.drawRoundedRect(QRectF(r.left(), r.top(), r.width() * self._level, 4), 2, 2)
        if self._peak > 0.02:
            x = r.width() * self._peak; p.setBrush(T.TEXT); p.drawRoundedRect(QRectF(x - 1.5, 1, 3, self.height() - 2), 1.5, 1.5)


class InfoBar(QWidget):
    """Windows info bar: severity icon, message and an optional action button"""
    ICON = {"info": (T.I_INFO, T.ACCENT), "success": (T.I_CHECK_CIRCLE, T.SUCCESS), "warn": (T.I_WARN, T.WARNING), "error": (T.I_ERROR, T.ERROR)}

    def __init__(self, parent=None):
        super().__init__(parent); self._level = "info"
        row = QHBoxLayout(self); row.setContentsMargins(14, 11, 12, 11); row.setSpacing(12)
        self.icon = QLabel(); self.icon.setFont(T.icon_font(16)); self.icon.setFixedWidth(18)
        self.icon.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        row.addWidget(self.icon, 0, Qt.AlignmentFlag.AlignTop)
        self.text = label("", 14, wrap=True); row.addWidget(self.text, 1)
        self.action = button(""); self.action.hide(); row.addWidget(self.action, 0, Qt.AlignmentFlag.AlignVCenter)
        self._on_action = None; self.action.clicked.connect(lambda: self._on_action and self._on_action())
        self.hide()

    def show_message(self, text, level="info", action=None, on_action=None):
        self._level = level; self.text.setText(text)
        glyph, col = self.ICON.get(level, self.ICON["info"])
        self.icon.setText(glyph); self.icon.setStyleSheet("color: %s; background: transparent; padding-top: 2px;" % col.name())
        self._on_action = on_action
        if action:
            self.action.setText(action); self.action.show()
        else:
            self.action.hide()
        self.setVisible(bool(text)); self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor("#353535") if self._level == "info" else T.CARD_STROKE, 1)); p.setBrush(T.INFO_BG.get(self._level, T.CARD))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 6, 6)


class SelectorBar(QWidget):
    """Windows 11 selector bar: text items, the selected one with an accent pill underneath"""
    changed = Signal(int)

    def __init__(self, items, parent=None):
        super().__init__(parent); self.items = items; self.current = 0; self._hover = -1; self._rects = []
        self.setFont(T.font(14)); self.setFixedHeight(40); self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus); self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(" / ".join(items))

    def set_current(self, i):
        self.current = i; self.update()

    def _layout(self):
        fm = self.fontMetrics(); x = 0; self._rects = []
        for t in self.items:
            w = fm.horizontalAdvance(t) + 24; self._rects.append(QRectF(x, 2, w, self.height() - 4)); x += w + 4
        return self._rects

    def sizeHint(self):
        r = self._layout(); return QSize(int(r[-1].right()) + 2, 40)

    def mouseMoveEvent(self, e):
        h = next((i for i, r in enumerate(self._layout()) if r.contains(e.position())), -1)
        if h != self._hover: self._hover = h; self.update()

    def leaveEvent(self, e):
        self._hover = -1; self.update()

    def mousePressEvent(self, e):
        i = next((i for i, r in enumerate(self._layout()) if r.contains(e.position())), -1)
        if i >= 0: self.current = i; self.update(); self.changed.emit(i)

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            i = (self.current + (1 if e.key() == Qt.Key.Key_Right else -1)) % len(self.items)
            self.current = i; self.update(); self.changed.emit(i)
        else: super().keyPressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for i, (t, r) in enumerate(zip(self.items, self._layout())):
            if i == self._hover and i != self.current:
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor("#2D2D2D")); p.drawRoundedRect(r, 4, 4)
            sel = i == self.current
            p.setFont(T.font(14, QFont.Weight.DemiBold if sel else QFont.Weight.Normal))
            p.setPen(T.TEXT if sel else T.TEXT_2); p.drawText(r.adjusted(0, -3, 0, -3), Qt.AlignmentFlag.AlignCenter, t)
            if sel:
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(T.ACCENT)
                p.drawRoundedRect(QRectF(r.center().x() - 8, r.bottom() - 4, 16, 3), 1.5, 1.5)
            if sel and self.hasFocus():
                p.setPen(QPen(T.TEXT, 2)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 4, 4)


class IconToggle(QAbstractButton):
    """small checkable icon button (pin = always on top)"""
    def __init__(self, glyph_off, glyph_on, tip, parent=None):
        super().__init__(parent); self.setCheckable(True); self._g = (glyph_off, glyph_on)
        self.setToolTip(tip); self.setAccessibleName(tip); self.setFixedSize(36, 32)
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def enterEvent(self, e): self.update(); super().enterEvent(e)
    def leaveEvent(self, e): self.update(); super().leaveEvent(e)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1); on = self.isChecked()
        if on:
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor("#1F3A47") if not self.underMouse() else QColor("#24485A")); p.drawRoundedRect(r, 4, 4)
        elif self.underMouse():
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor("#2D2D2D")); p.drawRoundedRect(r, 4, 4)
        p.setFont(T.icon_font(16)); p.setPen(T.ACCENT if on else T.TEXT_2)
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, self._g[1] if on else self._g[0])
        if self.hasFocus():
            p.setPen(QPen(T.TEXT, 2)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRoundedRect(r, 4, 4)


class StatusDot(QWidget):
    COLORS = {"off": QColor("#6E6E6E"), "ready": T.SUCCESS, "on_air": T.ACCENT, "error": T.ERROR}

    def __init__(self, parent=None):
        super().__init__(parent); self.setFixedSize(10, 10); self._state = "off"

    def set_state(self, s):
        if s != self._state: self._state = s; self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self.COLORS.get(self._state, self.COLORS["off"])); p.drawEllipse(QRectF(0, 0, 10, 10))


class KeyCap(QLabel):
    """a keyboard key as shown in Windows shortcut lists"""
    def __init__(self, text):
        super().__init__(text); self.setFont(T.font(12)); self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background: #383838; color: #FFFFFF; border: 1px solid #454545; border-bottom-color: #505050;"
                           "border-radius: 4px; padding: 2px 7px;")


class StepIndicator(QWidget):
    """'Step 2 of 5' progress: one pill per step"""
    def __init__(self, count, parent=None):
        super().__init__(parent); self.count = count; self.current = 0; self.setFixedHeight(4)

    def set_step(self, i):
        self.current = i; self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        gap = 6; w = (self.width() - gap * (self.count - 1)) / self.count
        for i in range(self.count):
            p.setBrush(T.ACCENT if i <= self.current else QColor("#3D3D3D"))
            p.drawRoundedRect(QRectF(i * (w + gap), 0, w, 4), 2, 2)
