"""Fluent building blocks drawn with QPainter: cards, setting rows, buttons, combo box, toggle switch, segmented
choice, slider, level meter, info bar, selector bar, scroll area and step indicator.

Motion: every state change glides (hover and press fades, sliding selection marks, the switch knob, sliders,
panels that open and close). Windows' 'Animation effects' switch turns it all off. Focus rings show only
while the keyboard is used."""
from PySide6.QtCore import (QEasingCurve, QEvent, QPoint, QPointF, QRectF, QSize, Qt, QTimer, QVariantAnimation, Signal)
from PySide6.QtGui import QBrush, QColor, QCursor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import (QAbstractButton, QAbstractSlider, QButtonGroup, QComboBox, QGraphicsOpacityEffect,
                               QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSizePolicy, QSlider,
                               QVBoxLayout, QWidget)

from . import theme as T

QWIDGETSIZE_MAX = 16777215
EASE = QEasingCurve.Type.OutCubic
mix = T.mix


# ====================================================================== motion helpers
class Tween:
    """a number that glides to each new target and repaints (or calls back) on every frame"""
    def __init__(self, owner, value=0.0, ms=150, curve=EASE, on_change=None):
        self.value = self.target = float(value); self._owner = owner; self._ms = ms
        self._cb = on_change or owner.update
        self._a = QVariantAnimation(owner); self._a.setEasingCurve(curve); self._a.valueChanged.connect(self._set)

    def _set(self, v):
        self.value = float(v); self._cb()

    def to(self, target, ms=None):
        target = float(target)
        if target == self.target: return
        self.target = target; self._a.stop()
        if T.reduced_motion() or not self._owner.isVisible():
            self._set(target); return
        self._a.setDuration(ms or self._ms); self._a.setStartValue(self.value); self._a.setEndValue(target); self._a.start()

    def snap(self, v):
        self._a.stop(); self.target = float(v); self._set(v)

    @property
    def running(self):
        return self._a.state() == QVariantAnimation.State.Running


class _Motion:
    """hover and press fades for painted controls (mixed in before the Qt class)"""
    def _motion(self):
        self._hov = Tween(self, 0, 120); self._prs = Tween(self, 0, 90)
        if isinstance(self, QAbstractButton):
            self.pressed.connect(lambda: self._prs.to(1)); self.released.connect(lambda: self._prs.to(0))

    def _mouse_inside(self):
        return self.rect().contains(self.mapFromGlobal(QCursor.pos()))

    def enterEvent(self, e):
        if self.isEnabled(): self._hov.to(1)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hov.to(0); super().leaveEvent(e)

    def changeEvent(self, e):
        if e.type() == QEvent.Type.EnabledChange and not self.isEnabled(): self._hov.snap(0); self._prs.snap(0)
        super().changeEvent(e)

    def hideEvent(self, e):
        self._hov.snap(0); self._prs.snap(0); super().hideEvent(e)


def focus_ring(p, rect, radius):
    p.setPen(QPen(T.TEXT, 2)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRoundedRect(rect, radius, radius)


def reveal(w, show, ms=220):
    """show or hide a widget by sliding its height open or closed and fading it"""
    a = getattr(w, "_reveal", None)
    running = a is not None and a.state() == QVariantAnimation.State.Running
    if T.reduced_motion() or not w.window().isVisible():
        if a is not None: a.stop()
        w._reveal_to = show; w.setGraphicsEffect(None); w.setMaximumHeight(QWIDGETSIZE_MAX); w.setVisible(show); return
    if getattr(w, "_reveal_to", None) == show and (running or w.isVisible() == show): return
    w._reveal_to = show
    if a is not None: a.stop()
    start = w.height() if w.isVisible() else 0
    if show:
        w.setMaximumHeight(start); w.setVisible(True)
        par = w.parentWidget()
        if par is not None and par.layout() is not None: par.layout().activate()
        end = w.heightForWidth(w.width()) if w.hasHeightForWidth() and w.width() > 0 else w.sizeHint().height()
        end = max(end, w.minimumSizeHint().height() if not w.hasHeightForWidth() else 0)
    else:
        end = 0
    eff = QGraphicsOpacityEffect(w); w.setGraphicsEffect(eff)
    op0 = start / end if show and end else 1.0 if not show else 0.0

    def step(t):
        w.setMaximumHeight(round(start + (end - start) * t))
        eff.setOpacity(op0 + (1 - op0) * t if show else 1 - t)

    def done():
        w.setGraphicsEffect(None); w.setMaximumHeight(QWIDGETSIZE_MAX)
        if not show: w.hide()
    a = QVariantAnimation(w); a.setDuration(ms); a.setEasingCurve(EASE); a.setStartValue(0.0); a.setEndValue(1.0)
    a.valueChanged.connect(step); a.finished.connect(done); w._reveal = a; step(0.0); a.start()


def slide_in(w, dx=0, dy=0, ms=260):
    """let a freshly shown panel glide the last few pixels into place while it fades in"""
    if T.reduced_motion() or not w.isVisible(): return
    old = getattr(w, "_slide", None)
    if old is not None and old.state() == QVariantAnimation.State.Running:
        old.stop(); base = w._slide_base
    else:
        base = QPoint(w.pos())
    w._slide_base = base
    eff = QGraphicsOpacityEffect(w); w.setGraphicsEffect(eff)

    def step(t):
        w.move(base.x() + round(dx * (1 - t)), base.y() + round(dy * (1 - t))); eff.setOpacity(t)

    def done():
        w.move(base); w.setGraphicsEffect(None)
    a = QVariantAnimation(w); a.setDuration(ms); a.setEasingCurve(EASE); a.setStartValue(0.0); a.setEndValue(1.0)
    a.valueChanged.connect(step); a.finished.connect(done); w._slide = a; step(0.0); a.start()


def fade_text_color(l, color, ms=160):
    """change a label's text colour smoothly"""
    old = getattr(l, "_color", None) or color
    l._color = QColor(color)
    a = getattr(l, "_color_anim", None)
    if a is not None: a.stop()

    def apply(t):
        l.setStyleSheet("color: %s; background: transparent;" % mix(old, color, t).name())
    if T.reduced_motion() or not l.isVisible() or old == color:
        apply(1.0); return
    a = QVariantAnimation(l); a.setDuration(ms); a.setStartValue(0.0); a.setEndValue(1.0)
    a.valueChanged.connect(apply); l._color_anim = a; a.start()


# ====================================================================== text
def label(text="", size=14, color=None, weight=QFont.Weight.Normal, wrap=False):
    l = QLabel(text); l.setFont(T.font(size, weight)); l.setWordWrap(wrap)
    l._color = QColor(color or T.TEXT)
    l.setStyleSheet("color: %s; background: transparent;" % l._color.name())
    return l


def title(text):    return label(text, 20, weight=QFont.Weight.DemiBold)
def subtitle(text): return label(text, 14, weight=QFont.Weight.DemiBold)
def caption(text, wrap=True): return label(text, 12, T.TEXT_3, wrap=wrap)


# ====================================================================== surfaces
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
        self.title = label(text, 14, wrap=True); col.addWidget(self.title)
        self.description = None
        if description:
            self.description = caption(description); col.addWidget(self.description)
        row.addLayout(col, 1)
        if control is not None:
            if isinstance(control, QWidget): row.addWidget(control, 0, Qt.AlignmentFlag.AlignVCenter)
            else: row.addLayout(control)
        self.setMinimumHeight(36)


# ====================================================================== buttons
def _control_border(rect, top, bottom):
    g = QLinearGradient(0, rect.top(), 0, rect.bottom())
    g.setColorAt(0.0, top); g.setColorAt(0.85, top); g.setColorAt(1.0, bottom)
    return QPen(QBrush(g), 1)


class Button(_Motion, QPushButton):
    """Fluent button: standard, accent (the one main action) or link"""
    def __init__(self, text, kind="standard"):
        QPushButton.__init__(self, text); self.kind = kind
        self.setFont(T.font(14)); self.setCursor(Qt.CursorShape.PointingHandCursor); self.setFixedHeight(32)
        self._motion()

    def sizeHint(self):
        pad = 8 if self.kind == "link" else 14
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 2 * pad + 2, 32)

    def minimumSizeHint(self):
        return self.sizeHint()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        h, d, en = self._hov.value, self._prs.value, self.isEnabled()
        if self.kind == "accent":
            if en:
                bg = mix(mix(T.ACCENT, T.ACCENT_HOVER, h), T.ACCENT_DOWN, d); fg = mix(T.ON_ACCENT, QColor("#1B3A4A"), d)
                pen = _control_border(r, mix(bg, QColor("#FFFFFF"), 0.12 * (1 - d)), mix(bg, QColor("#000000"), 0.22 * (1 - d)))
            else:
                bg, fg, pen = QColor("#434343"), QColor("#A0A0A0"), QPen(QColor("#434343"), 1)
        elif self.kind == "link":
            bg = QColor(255, 255, 255, round(14 * h * (1 - 0.4 * d))); pen = Qt.PenStyle.NoPen
            fg = mix(T.ACCENT, QColor("#99E0FF"), d) if en else T.TEXT_DISABLED
        else:
            if en:
                bg = mix(mix(T.CONTROL, T.CONTROL_HOVER, h), T.CONTROL_DOWN, d); fg = mix(T.TEXT, T.TEXT_2, d)
                pen = _control_border(r, mix(T.CONTROL_STROKE, QColor("#333333"), d), mix(QColor("#464646"), QColor("#333333"), d))
            else:
                bg, fg, pen = QColor("#2A2A2A"), T.TEXT_DISABLED, QPen(QColor("#333333"), 1)
        p.setPen(pen); p.setBrush(bg); p.drawRoundedRect(r, T.RADIUS, T.RADIUS)
        p.setFont(self.font()); p.setPen(fg); p.drawText(QRectF(self.rect()).adjusted(0, -1, 0, -1), Qt.AlignmentFlag.AlignCenter, self.text())
        if T.focus_visible(self): focus_ring(p, r.adjusted(0.5, 0.5, -0.5, -0.5), T.RADIUS)


def button(text, accent=False, link=False):
    return Button(text, "accent" if accent else "link" if link else "standard")


class ComboBox(_Motion, QComboBox):
    """drop-down drawn like a Fluent button; the mouse wheel scrolls the page, not the choice"""
    def __init__(self, parent=None):
        QComboBox.__init__(self, parent); self._motion()
        self.setFont(T.font(14)); self.setCursor(Qt.CursorShape.PointingHandCursor); self.setFixedHeight(32)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def wheelEvent(self, e):
        e.ignore()

    def mousePressEvent(self, e):
        self._prs.to(1); super().mousePressEvent(e)

    def showPopup(self):
        super().showPopup(); self._prs.to(0)

    def hidePopup(self):
        super().hidePopup(); self._prs.to(0); self._hov.to(1 if self._mouse_inside() else 0)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        h, d, en = self._hov.value, self._prs.value, self.isEnabled()
        bg = mix(mix(T.CONTROL, T.CONTROL_HOVER, h), T.CONTROL_DOWN, d) if en else QColor("#2A2A2A")
        p.setPen(_control_border(r, T.CONTROL_STROKE, QColor("#464646")) if en else QPen(QColor("#333333"), 1))
        p.setBrush(bg); p.drawRoundedRect(r, T.RADIUS, T.RADIUS)
        p.setPen(T.TEXT if en else T.TEXT_DISABLED); p.setFont(self.font())
        tr_ = QRectF(11, 0, self.width() - 11 - 34, self.height() - 1)
        p.drawText(tr_, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                   self.fontMetrics().elidedText(self.currentText(), Qt.TextElideMode.ElideRight, int(tr_.width())))
        p.setFont(T.icon_font(12)); p.setPen(mix(T.TEXT_2, T.TEXT, h) if en else T.TEXT_DISABLED)
        p.drawText(QRectF(self.width() - 34, 1 + 2 * d, 26, self.height() - 2), Qt.AlignmentFlag.AlignCenter, T.I_CHEVRON_DOWN)
        if T.focus_visible(self): focus_ring(p, r.adjusted(0.5, 0.5, -0.5, -0.5), T.RADIUS)


# ====================================================================== toggle switch
class ToggleSwitch(_Motion, QAbstractButton):
    """Windows toggle switch with an On / Off label on its left; the knob slides, grows on hover and stretches
    while pressed"""
    def __init__(self, on_text="", off_text="", parent=None):
        QAbstractButton.__init__(self, parent); self.setCheckable(True)
        self._on_text, self._off_text = on_text, off_text
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFont(T.font(14)); self._motion()
        self._pos = Tween(self, 0, 200)
        self.toggled.connect(lambda on: self._pos.to(1.0 if on else 0.0))

    def setChecked(self, on):
        super().setChecked(on); self._pos.to(1.0 if on else 0.0)

    def _text_w(self):
        if not (self._on_text or self._off_text): return 0
        fm = self.fontMetrics(); return max(fm.horizontalAdvance(self._on_text), fm.horizontalAdvance(self._off_text)) + 12

    def sizeHint(self):
        return QSize(40 + self._text_w(), 24)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        tw = self._text_w(); on = self.isChecked(); en = self.isEnabled()
        pos, h, d = self._pos.value, self._hov.value, self._prs.value
        if tw:
            p.setPen(T.TEXT if en else T.TEXT_DISABLED)
            p.drawText(QRectF(0, 0, tw - 12, self.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                       self._on_text if on else self._off_text)
        r = QRectF(tw + 0.5, (self.height() - 20) / 2 + 0.5, 39, 19)
        if en:
            off_fill = mix(QColor("#272727"), QColor("#2F2F2F"), h); on_fill = mix(T.ACCENT, T.ACCENT_HOVER, h)
            fill = mix(off_fill, on_fill, pos); border = mix(T.TEXT_2, on_fill, pos); knob = mix(T.TEXT_2, T.ON_ACCENT, pos)
        else:
            fill = mix(QColor("#272727"), T.TEXT_DISABLED, pos); border = T.TEXT_DISABLED; knob = mix(T.TEXT_DISABLED, QColor("#2B2B2B"), pos)
        p.setPen(QPen(border, 1)); p.setBrush(fill); p.drawRoundedRect(r, 9.5, 9.5)
        size = 10 + 2 * h - 0.5 * d; kw = size + 5 * d
        cx = r.left() + 10 + pos * 19 + 2.5 * d * (1 - 2 * pos)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(knob)
        p.drawRoundedRect(QRectF(cx - kw / 2, r.center().y() - size / 2, kw, size), size / 2, size / 2)
        if T.focus_visible(self): focus_ring(p, r.adjusted(-3, -3, 3, 3), 12)


# ====================================================================== segmented choice
class _Segment(_Motion, QAbstractButton):
    def __init__(self, text, parent=None):
        QAbstractButton.__init__(self, parent); self.setText(text); self.setCheckable(True); self.setAccessibleName(text)
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFont(T.font(14)); self.setMinimumHeight(32)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._motion(); self._sel = Tween(self, 0, 200)
        self.toggled.connect(lambda on: self._sel.to(1.0 if on else 0.0))

    def sizeHint(self):
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 28, 32)

    def minimumSizeHint(self):
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 16, 32)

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
        r = QRectF(self.rect()).adjusted(2, 2, -2, -2); en = self.isEnabled()
        h, d, s = self._hov.value, self._prs.value, self._sel.value
        hover = h * (1 - s)
        if hover > 0.01:
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(255, 255, 255, round(10 * hover))); p.drawRoundedRect(r, 4, 4)
        fg = mix(T.TEXT_2, T.TEXT, s) if en else T.TEXT_DISABLED
        p.setPen(mix(fg, T.TEXT_3, 0.6 * d)); p.setFont(self.font())
        p.drawText(r.adjusted(0, -1, 0, -1), Qt.AlignmentFlag.AlignCenter, self.text())
        if T.focus_visible(self): focus_ring(p, r.adjusted(-1, -1, 1, 1), 5)


class Segmented(QWidget):
    """one choice out of a few, all visible (role, aircraft, flight phase); the selection glides to the new choice"""
    changed = Signal(object)

    def __init__(self, items, columns=None, parent=None):
        super().__init__(parent)
        g = QGridLayout(self); g.setContentsMargins(2, 2, 2, 2); g.setSpacing(0)
        cols = columns or len(items)
        self.group = QButtonGroup(self); self.group.setExclusive(True); self.keys = {}
        for i, (value, text) in enumerate(items):
            k = _Segment(text, self); self.keys[value] = k; self.group.addButton(k)
            g.addWidget(k, i // cols, i % cols)
            k.clicked.connect(lambda _c=False, v=value: self.changed.emit(v))
        for c in range(cols): g.setColumnStretch(c, 1)
        self._mark = None
        self._slide = QVariantAnimation(self); self._slide.setDuration(260); self._slide.setEasingCurve(EASE)
        self._slide.valueChanged.connect(self._set_mark)
        self._en = Tween(self, 1, 180)
        self.group.buttonToggled.connect(self._toggled)

    def _set_mark(self, r):
        self._mark = QRectF(r); self.update()

    def _target(self):
        k = self.group.checkedButton()
        return QRectF(k.geometry()).adjusted(2, 2, -2, -2) if k else None

    def _toggled(self, k, on):
        if not on: return
        end = QRectF(k.geometry()).adjusted(2, 2, -2, -2)
        start = self._mark if self._slide.state() == QVariantAnimation.State.Running else self._last
        self._slide.stop()
        if start is None or T.reduced_motion() or not self.isVisible():
            self._mark = None; self.update(); return
        self._slide.setStartValue(QRectF(start)); self._slide.setEndValue(end); self._slide.start()

    @property
    def _last(self):
        return getattr(self, "_drawn", None)

    def set_value(self, value):
        k = self.keys.get(value)
        if k and not k.isChecked(): k.setChecked(True)

    def set_enabled(self, on):
        for k in self.keys.values(): k.setEnabled(on)
        self._en.to(1.0 if on else 0.0)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor("#3A3A3A"), 1)); p.setBrush(T.SUBTLE)
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 6, 6)
        r = self._mark if self._slide.state() == QVariantAnimation.State.Running and self._mark else self._target()
        self._drawn = QRectF(r) if r else None
        if r is None: return
        en = self._en.value
        p.setPen(QPen(mix(QColor("#3A3A3A"), QColor("#454545"), en), 1)); p.setBrush(mix(QColor("#2E2E2E"), QColor("#3A3A3A"), en))
        p.drawRoundedRect(r, 4, 4)
        if en > 0.01:
            c = QColor(T.ACCENT); c.setAlphaF(en)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(c)
            p.drawRoundedRect(QRectF(r.center().x() - 8, r.bottom() - 3, 16, 3), 1.5, 1.5)


# ====================================================================== slider
class Slider(_Motion, QSlider):
    """Fluent slider working on a real value range. The thumb glides to clicked or reset positions and follows
    the mouse exactly while dragged; the mouse wheel scrolls the page instead of moving the value."""
    STEPS = 200

    def __init__(self, lo, hi, value, parent=None):
        QSlider.__init__(self, Qt.Orientation.Horizontal, parent)
        self.lo, self.hi = float(lo), float(hi); self._drag = False
        self._motion(); self._shown = Tween(self, 0, 180)
        self.setRange(0, self.STEPS); self.setSingleStep(5); self.setPageStep(20)
        self.setFixedHeight(32); self.setCursor(Qt.CursorShape.PointingHandCursor); self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.set_real(value)

    def real(self):   return self.lo + (self.hi - self.lo) * self.value() / self.STEPS
    def set_real(self, v): self.setValue(round((float(v) - self.lo) / (self.hi - self.lo) * self.STEPS))

    def sliderChange(self, change):
        super().sliderChange(change)
        if change == QAbstractSlider.SliderChange.SliderValueChange:
            if self._drag: self._shown.snap(self.value())
            else: self._shown.to(self.value())

    def _x(self, v):  return 10 + (self.width() - 20) * v / self.STEPS

    def wheelEvent(self, e):
        e.ignore()

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._prs.to(1)
            near = abs(e.position().x() - self._x(self._shown.value)) <= 12
            self._drag = near; self._set_from(e.position().x()); self._drag = True; e.accept()

    def mouseMoveEvent(self, e):
        if self._drag:
            if self._shown.running: self._shown.snap(self.value())
            self._set_from(e.position().x())

    def mouseReleaseEvent(self, e):
        self._drag = False; self._prs.to(0)

    def _set_from(self, x):
        self.setValue(round(max(0.0, min(1.0, (x - 10) / max(1, self.width() - 20))) * self.STEPS))

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cy = self.height() / 2; x = self._x(self._shown.value); en = self.isEnabled()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(T.TRACK); p.drawRoundedRect(QRectF(10, cy - 2, self.width() - 20, 4), 2, 2)
        p.setBrush(T.ACCENT if en else T.TEXT_DISABLED); p.drawRoundedRect(QRectF(10, cy - 2, max(0.0, x - 10), 4), 2, 2)
        p.setBrush(QColor("#454545")); p.setPen(QPen(QColor("#3A3A3A"), 1)); p.drawEllipse(QPointF(x, cy), 10, 10)
        inner = 6 + self._hov.value - 2.5 * self._prs.value
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(mix(T.ACCENT, T.ACCENT_HOVER, self._prs.value) if en else T.TEXT_DISABLED)
        p.drawEllipse(QPointF(x, cy), inner, inner)
        if T.focus_visible(self):
            p.setPen(QPen(T.TEXT, 2)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawEllipse(QPointF(x, cy), 13, 13)


# ====================================================================== level meter
class LevelMeter(QWidget):
    """microphone level: a slim bar that rises fast and falls smoothly, with a peak mark that holds briefly"""
    def __init__(self, parent=None):
        super().__init__(parent); self.setFixedHeight(12)
        self._target = self._level = self._peak = 0.0; self._hold = 0
        self._timer = QTimer(self, interval=16); self._timer.timeout.connect(self._step)

    def set_level(self, v):
        self._target = max(0.0, min(1.0, v))
        if not self._timer.isActive() and self.isVisible() and (self._target > 0.001 or self._level > 0.001 or self._peak > 0.001):
            self._timer.start()

    def _step(self):
        k = 0.5 if self._target > self._level else 0.12
        self._level += (self._target - self._level) * k
        if self._level >= self._peak: self._peak = self._level; self._hold = 40
        elif self._hold > 0: self._hold -= 1
        else: self._peak = max(self._level, self._peak - 0.01)
        self.update()
        if self._target <= 0.001 and self._level < 0.002 and self._peak < 0.002:
            self._level = self._peak = 0.0; self._timer.stop()

    def hideEvent(self, e):
        self._timer.stop(); super().hideEvent(e)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        r = QRectF(0, (self.height() - 4) / 2, self.width(), 4)
        p.setBrush(T.TRACK); p.drawRoundedRect(r, 2, 2)
        if self._level > 0.005:
            p.setBrush(T.ACCENT); p.drawRoundedRect(QRectF(r.left(), r.top(), max(4.0, r.width() * self._level), 4), 2, 2)
        if self._peak > 0.02:
            x = r.width() * self._peak; c = QColor(T.TEXT); c.setAlphaF(min(1.0, 0.4 + self._hold / 40))
            p.setBrush(c); p.drawRoundedRect(QRectF(min(x, r.width() - 3) - 1.5, 1, 3, self.height() - 2), 1.5, 1.5)


# ====================================================================== info bar
class InfoBar(QWidget):
    """Windows info bar: severity icon, message and an optional action button; slides open and closed"""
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
        if text:
            self._level = level; self.text.setText(text)
            glyph, col = self.ICON.get(level, self.ICON["info"])
            self.icon.setText(glyph); self.icon.setStyleSheet("color: %s; background: transparent; padding-top: 2px;" % col.name())
            self._on_action = on_action
            if action:
                self.action.setText(action); self.action.show()
            else:
                self.action.hide()
            self.update()
        reveal(self, bool(text))

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor("#353535") if self._level == "info" else T.CARD_STROKE, 1)); p.setBrush(T.INFO_BG.get(self._level, T.CARD))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 6, 6)


# ====================================================================== selector bar
class SelectorBar(QWidget):
    """Windows 11 selector bar: text items, the selected one with an accent pill that stretches across to the
    new item"""
    changed = Signal(int)

    def __init__(self, items, parent=None):
        super().__init__(parent); self.items = items; self.current = 0; self._prev = 0; self._hover = -1; self._rects = []
        self.setFont(T.font(14)); self.setFixedHeight(40); self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus); self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(" / ".join(items))
        self._hov = [Tween(self, 0, 120) for _ in items]
        self._move = Tween(self, 1, 340, QEasingCurve.Type.Linear)
        self._from = None

    def set_current(self, i):
        if i == self.current: return
        self._from = self._pill_now(); self._prev = self.current; self.current = i
        self._move.snap(0.0); self._move.to(1.0)
        self.update()

    def _layout(self):
        fm = self.fontMetrics(); x = 0; self._rects = []
        for t in self.items:
            w = fm.horizontalAdvance(t) + 24; self._rects.append(QRectF(x, 2, w, self.height() - 4)); x += w + 4
        return self._rects

    def _pill(self, i):
        r = self._layout()[i]; return QRectF(r.center().x() - 8, r.bottom() - 4, 16, 3)

    def _pill_now(self):
        end = self._pill(self.current); t = self._move.value
        if self._from is None or t >= 1.0: return end
        fast, slow = 1 - (1 - t) ** 4, t * t * (3 - 2 * t)
        a, b = self._from, end
        if b.left() >= a.left(): left, right = a.left() + (b.left() - a.left()) * slow, a.right() + (b.right() - a.right()) * fast
        else: left, right = a.left() + (b.left() - a.left()) * fast, a.right() + (b.right() - a.right()) * slow
        return QRectF(left, end.top(), right - left, end.height())

    def sizeHint(self):
        r = self._layout(); return QSize(int(r[-1].right()) + 2, 40)

    def _hit(self, pos):
        return next((i for i, r in enumerate(self._layout()) if r.contains(pos)), -1)

    def mouseMoveEvent(self, e):
        h = self._hit(e.position())
        if h != self._hover:
            self._hover = h
            for i, tw in enumerate(self._hov): tw.to(1.0 if i == h else 0.0)

    def leaveEvent(self, e):
        self._hover = -1
        for tw in self._hov: tw.to(0.0)

    def mousePressEvent(self, e):
        i = self._hit(e.position())
        if i >= 0 and i != self.current: self.set_current(i); self.changed.emit(i)

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            i = (self.current + (1 if e.key() == Qt.Key.Key_Right else -1)) % len(self.items)
            self.set_current(i); self.changed.emit(i)
        else: super().keyPressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = self._move.value
        for i, (text, r) in enumerate(zip(self.items, self._layout())):
            sel = 1.0 if i == self.current else 0.0
            if i == self.current: sel = t
            elif i == self._prev and t < 1: sel = 1 - t
            h = self._hov[i].value * (1 - (1.0 if i == self.current else 0.0))
            if h > 0.01:
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(255, 255, 255, round(13 * h))); p.drawRoundedRect(r, 4, 4)
            p.setFont(T.font(14, QFont.Weight.DemiBold if i == self.current else QFont.Weight.Normal))
            p.setPen(mix(T.TEXT_2, T.TEXT, sel)); p.drawText(r.adjusted(0, -3, 0, -3), Qt.AlignmentFlag.AlignCenter, text)
            if i == self.current and T.focus_visible(self): focus_ring(p, r.adjusted(1, 1, -1, -1), 4)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(T.ACCENT); p.drawRoundedRect(self._pill_now(), 1.5, 1.5)


# ====================================================================== small parts
class IconToggle(_Motion, QAbstractButton):
    """small checkable icon button (pin = always on top)"""
    def __init__(self, glyph_off, glyph_on, tip, parent=None):
        QAbstractButton.__init__(self, parent); self.setCheckable(True); self._g = (glyph_off, glyph_on)
        self.setToolTip(tip); self.setAccessibleName(tip); self.setFixedSize(36, 32)
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._motion(); self._on = Tween(self, 0, 160)
        self.toggled.connect(lambda on: self._on.to(1.0 if on else 0.0))

    def setChecked(self, on):
        super().setChecked(on); self._on.to(1.0 if on else 0.0)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1); on, h, d = self._on.value, self._hov.value, self._prs.value
        off_bg = QColor(255, 255, 255, round(13 * h - 5 * d)); on_bg = mix(QColor("#1F3A47"), QColor("#24485A"), h)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(mix(off_bg, on_bg, on)); p.drawRoundedRect(r, 4, 4)
        p.setFont(T.icon_font(16)); p.setPen(mix(T.TEXT_2, T.ACCENT, on))
        p.drawText(r.adjusted(0, d, 0, d), Qt.AlignmentFlag.AlignCenter, self._g[1] if self.isChecked() else self._g[0])
        if T.focus_visible(self): focus_ring(p, r, 4)


class StatusDot(QWidget):
    """state colour that fades between states; on air it sends out a soft pulse"""
    COLORS = {"off": QColor("#6E6E6E"), "ready": T.SUCCESS, "on_air": T.ACCENT, "error": T.ERROR}

    def __init__(self, parent=None):
        super().__init__(parent); self.setFixedSize(20, 20); self._state = "off"
        self._from = self._to = self.COLORS["off"]; self._t = Tween(self, 1, 220)
        self._pulse = QVariantAnimation(self); self._pulse.setStartValue(0.0); self._pulse.setEndValue(1.0)
        self._pulse.setDuration(1300); self._pulse.setLoopCount(-1); self._pulse.valueChanged.connect(lambda _v: self.update())

    def set_state(self, s):
        if s == self._state: return
        self._from = mix(self._from, self._to, self._t.value); self._to = self.COLORS.get(s, self.COLORS["off"])
        self._state = s; self._t.snap(0.0); self._t.to(1.0)
        if s == "on_air" and not T.reduced_motion(): self._pulse.start()
        else: self._pulse.stop()
        self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        c = mix(self._from, self._to, self._t.value); centre = QPointF(self.width() / 2, self.height() / 2)
        if self._pulse.state() == QVariantAnimation.State.Running:
            t = float(self._pulse.currentValue() or 0.0); halo = QColor(c); halo.setAlphaF(0.45 * (1 - t))
            p.setBrush(halo); p.drawEllipse(centre, 5 + 5 * t, 5 + 5 * t)
        p.setBrush(c); p.drawEllipse(centre, 5, 5)


class KeyCap(QLabel):
    """a keyboard key as shown in Windows shortcut lists"""
    def __init__(self, text):
        super().__init__(text); self.setFont(T.font(12)); self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background: #383838; color: #FFFFFF; border: 1px solid #454545; border-bottom-color: #505050;"
                           "border-radius: 4px; padding: 2px 7px;")


class StepIndicator(QWidget):
    """'Step 2 of 5' progress: one pill per step, filling smoothly"""
    def __init__(self, count, parent=None):
        super().__init__(parent); self.count = count; self.current = 0; self.setFixedHeight(4)
        self._fill = Tween(self, 1, 380)

    def set_step(self, i):
        self.current = i; self._fill.to(i + 1)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        gap = 6; w = (self.width() - gap * (self.count - 1)) / self.count; f = self._fill.value
        for i in range(self.count):
            x = i * (w + gap); p.setBrush(QColor("#3D3D3D")); p.drawRoundedRect(QRectF(x, 0, w, 4), 2, 2)
            part = max(0.0, min(1.0, f - i))
            if part > 0.01:
                p.setBrush(T.ACCENT); p.drawRoundedRect(QRectF(x, 0, max(4.0, w * part), 4), 2, 2)


# ====================================================================== scrolling
class _OverlayBar(QWidget):
    """Windows 11 scroll bar floating over the page edge: a thin line that widens under the mouse"""
    def __init__(self, area):
        super().__init__(area); self.area = area; self.setMouseTracking(True)
        self._hov = Tween(self, 0, 140); self._act = Tween(self, 0, 200); self._drag = None
        self._idle = QTimer(self, singleShot=True, interval=900); self._idle.timeout.connect(lambda: self._act.to(0, 400))
        bar = area.verticalScrollBar(); bar.rangeChanged.connect(self._sync); bar.valueChanged.connect(self._moved)

    def place(self):
        self.setGeometry(self.area.width() - 12, 2, 12, self.area.height() - 4); self.raise_(); self._sync()

    def _sync(self, *_):
        self.setVisible(self.area.verticalScrollBar().maximum() > 0); self.update()

    def _moved(self, _v):
        self._act.to(1, 120); self._idle.start(); self.update()

    def _thumb(self):
        bar = self.area.verticalScrollBar(); total = bar.maximum() + bar.pageStep()
        h = max(32.0, self.height() * bar.pageStep() / max(1, total))
        y = (self.height() - h) * bar.value() / max(1, bar.maximum())
        return QRectF(0, y, self.width(), h)

    def enterEvent(self, e): self._hov.to(1)
    def leaveEvent(self, e):
        if self._drag is None: self._hov.to(0)

    def mousePressEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton: return
        th = self._thumb(); y = e.position().y()
        if th.top() <= y <= th.bottom(): self._drag = (y, self.area.verticalScrollBar().value())
        else:
            bar = self.area.verticalScrollBar()
            self.area.scroll_to(bar.value() + (bar.pageStep() if y > th.bottom() else -bar.pageStep()))

    def mouseMoveEvent(self, e):
        if self._drag is None: return
        bar = self.area.verticalScrollBar(); y0, v0 = self._drag
        free = max(1.0, self.height() - self._thumb().height())
        self.area.stop_scroll(); bar.setValue(round(v0 + (e.position().y() - y0) / free * bar.maximum()))

    def mouseReleaseEvent(self, e):
        self._drag = None
        if not self.rect().contains(e.position().toPoint()): self._hov.to(0)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        h, act = self._hov.value, max(self._act.value, self._hov.value)
        th = self._thumb(); w = 2 + 4 * h
        if h > 0.01:
            p.setBrush(QColor(255, 255, 255, round(10 * h))); p.drawRoundedRect(QRectF(self.width() - 4 - w - 2, 0, w + 4, self.height()), 4, 4)
        c = QColor("#9A9A9A"); c.setAlphaF(0.45 + 0.4 * act)
        p.setBrush(c); p.drawRoundedRect(QRectF(self.width() - 4 - w, th.top() + 1, w, th.height() - 2), w / 2, w / 2)


class ScrollArea(QScrollArea):
    """page scroller: smooth wheel scrolling, an overlay scroll bar that takes no width (so every page has the
    same layout), and controls inside never steal the wheel"""
    STEP = 90       # pixels per wheel notch

    def __init__(self, page):
        super().__init__(); self.setWidgetResizable(True); self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); self.setWidget(page)
        self._target = None
        self._anim = QVariantAnimation(self); self._anim.setEasingCurve(EASE); self._anim.setDuration(280)
        self._anim.valueChanged.connect(lambda v: self.verticalScrollBar().setValue(round(v)))
        self.overlay = _OverlayBar(self)

    def stop_scroll(self):
        self._anim.stop(); self._target = None

    def scroll_to(self, value):
        bar = self.verticalScrollBar(); value = max(0, min(bar.maximum(), value)); self._target = value
        if T.reduced_motion():
            bar.setValue(value); return
        self._anim.stop(); self._anim.setStartValue(float(bar.value())); self._anim.setEndValue(float(value)); self._anim.start()

    def wheelEvent(self, e):
        bar = self.verticalScrollBar()
        if bar.maximum() == 0: e.ignore(); return
        if not e.pixelDelta().isNull():                      # touchpad: already smooth
            self.stop_scroll(); bar.setValue(bar.value() - e.pixelDelta().y()); e.accept(); return
        running = self._anim.state() == QVariantAnimation.State.Running and self._target is not None
        base = self._target if running else bar.value()
        self.scroll_to(round(base - e.angleDelta().y() / 120 * self.STEP)); e.accept()

    def resizeEvent(self, e):
        super().resizeEvent(e); self.overlay.place()
