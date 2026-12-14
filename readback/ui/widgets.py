"""Hand-drawn widgets of the printer world: housing keys, status lamp, printed fields, scales and the paper strip."""
import math

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import QAbstractButton, QButtonGroup, QHBoxLayout, QLabel, QSizePolicy, QSlider, QWidget

from . import theme as T


# ------------------------------------------------------------------------------------ housing
class Housing(QWidget):
    """matte grey printer body; children sit on it"""
    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), T.HOUSING)
        p.setPen(QPen(T.HOUSING_EDGE, 1)); p.drawLine(0, self.height() - 1, self.width(), self.height() - 1)


class Lamp(QWidget):
    """recessed indicator lamp: off, ready (paper-white), on air (amber), fault (red)"""
    COLORS = {"off": None, "ready": QColor("#D9D5C8"), "on_air": T.AMBER, "error": T.ERRATA}

    def __init__(self, parent=None):
        super().__init__(parent); self.setFixedSize(18, 18); self._state = "off"; self.setAccessibleName("Status")

    def set_state(self, state):
        if state != self._state: self._state = state; self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = QPointF(9, 9)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(T.SLOT); p.drawEllipse(c, 8.5, 8.5)          # bezel hole
        col = self.COLORS[self._state]
        if col is None:
            p.setBrush(QColor("#2B2E2C")); p.drawEllipse(c, 5.5, 5.5); return
        g = QRadialGradient(QPointF(7.5, 7.5), 7)
        g.setColorAt(0, col.lighter(135)); g.setColorAt(0.6, col); g.setColorAt(1, col.darker(160))
        p.setBrush(g); p.drawEllipse(c, 5.5, 5.5)


class HousingKey(QAbstractButton):
    """moulded key on the printer housing; checkable keys show a lit bar when latched"""
    def __init__(self, text, parent=None, checkable=False, accent=False):
        super().__init__(parent); self.setText(text); self.setCheckable(checkable); self._accent = accent; self.setAccessibleName(text)
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFont(T.font(11, QFont.Weight.DemiBold, 1.2)); self.setMinimumHeight(30)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

    def sizeHint(self):
        from PySide6.QtCore import QSize
        w = self.fontMetrics().horizontalAdvance(self.text().upper()) + 30
        return QSize(max(w, 64), 30)

    def enterEvent(self, e): self.update(); super().enterEvent(e)
    def leaveEvent(self, e): self.update(); super().leaveEvent(e)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -1.5)
        down = self.isDown()
        face = T.KEY_DOWN if down else (T.KEY_FACE_HOVER if self.underMouse() and self.isEnabled() else T.KEY_FACE)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(T.HOUSING_EDGE); p.drawRoundedRect(r.translated(0, 1.5), 3, 3)               # key skirt
        p.setBrush(face); p.drawRoundedRect(r.translated(0, 1 if down else 0), 3, 3)
        lit = self.isChecked() or (self._accent and not self.isCheckable())
        text_col = T.ON_HOUSING if (lit or self.underMouse()) else T.ON_HOUSING_SOFT
        if not self.isEnabled(): text_col = QColor("#5E615C")
        if self.isChecked():
            p.setBrush(T.AMBER); p.drawRect(QRectF(r.left() + 10, r.bottom() - 5, r.width() - 20, 2))
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(T.AMBER, 1.5)); p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 2.5, 2.5)
        p.setPen(text_col); p.setFont(self.font())
        p.drawText(r.translated(0, (1 if down else 0) - (2 if self.isChecked() else 0)), Qt.AlignmentFlag.AlignCenter, self.text())


class PaperSlot(QWidget):
    """the dark slit the paper comes out of"""
    def __init__(self, parent=None):
        super().__init__(parent); self.setFixedHeight(10)

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), T.HOUSING)
        p.fillRect(14, 2, self.width() - 28, 5, T.SLOT)


# ------------------------------------------------------------------------------------ paper
class PaperStrip(QWidget):
    """thermal paper strip hanging out of the printer, torn off at the bottom"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setContentsMargins(14 + 22, 6, 14 + 22, 26)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), T.HOUSING)
        x0, x1, bottom = 14, self.width() - 14, self.height() - 12
        path = QPainterPath(); path.moveTo(x0, 0); path.lineTo(x1, 0); path.lineTo(x1, bottom)
        step = 6.0; n = int((x1 - x0) / step)                                                    # torn tear-bar edge
        for i in range(n + 1):
            x = x1 - i * step
            path.lineTo(x - step / 2, bottom + (3 if i % 2 == 0 else 1.2)); path.lineTo(max(x - step, x0), bottom)
        path.lineTo(x0, 0); path.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 60)); p.drawPath(path.translated(0, 2))                       # shadow on the housing
        p.setBrush(T.PAPER); p.drawPath(path)
        from PySide6.QtGui import QLinearGradient
        shade = QLinearGradient(0, 0, 0, 12)                                                    # paper curls out of the slot
        shade.setColorAt(0, QColor(0, 0, 0, 40)); shade.setColorAt(1, QColor(0, 0, 0, 0))
        p.setBrush(shade); p.drawRect(QRectF(x0, 0, x1 - x0, 12))


class Rule(QWidget):
    """printed hairline, optionally with a heading set into it:  -- RADIO -------- 1432Z"""
    def __init__(self, left="", right="", parent=None, dashed=False):
        super().__init__(parent); self._l, self._r, self._dashed = left, right, dashed
        self.setFixedHeight(18 if (left or right) else 9); self.setFont(T.font(10, QFont.Weight.DemiBold, 1.4))

    def set_text(self, left=None, right=None):
        if left is not None: self._l = left
        if right is not None: self._r = right
        self.update()

    def paintEvent(self, _):
        p = QPainter(self); y = self.height() // 2
        pen = QPen(T.INK if (self._l or self._r) else T.HAIRLINE, 1)
        if self._dashed: pen.setDashPattern([3, 3])
        fm = self.fontMetrics(); p.setFont(self.font())
        lw = fm.horizontalAdvance(self._l.upper()) if self._l else 0
        rw = fm.horizontalAdvance(self._r.upper()) if self._r else 0
        x0 = (lw + 8) if lw else 0; x1 = self.width() - ((rw + 8) if rw else 0)
        p.setPen(pen); p.drawLine(x0, y, x1, y)
        p.setPen(T.INK)
        if lw: p.drawText(0, 0, lw + 2, self.height(), Qt.AlignmentFlag.AlignVCenter, self._l)
        if rw: p.drawText(self.width() - rw - 1, 0, rw + 1, self.height(), Qt.AlignmentFlag.AlignVCenter, self._r)


def label(text="", size=12, soft=False, weight=QFont.Weight.Normal, caps=True, wrap=False, spacing=0.4):
    l = QLabel(text); l.setFont(T.font(size, weight, spacing, caps))
    l.setStyleSheet("color: %s; background: transparent;" % (T.INK_SOFT if soft else T.INK).name())
    if wrap: l.setWordWrap(True)
    return l


class FieldKey(QAbstractButton):
    """a printed field on the strip. latched = black-filled, unavailable = struck through"""
    def __init__(self, text, parent=None, number=None, checkable=True):
        super().__init__(parent); self.setText(text); self.setCheckable(checkable); self._number = number
        self.edge_right = True; self.edge_bottom = True
        self.setAccessibleName(text if number is None else "%d %s" % (number, text))
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFont(T.font(12, QFont.Weight.Medium, 0.8)); self.setFixedHeight(30)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self):
        from PySide6.QtCore import QSize
        return QSize(self.fontMetrics().horizontalAdvance(self.text().upper()) + (34 if self._number else 20), 30)

    def minimumSizeHint(self):
        from PySide6.QtCore import QSize
        return QSize(self.fontMetrics().horizontalAdvance(self.text().upper()) + (26 if self._number else 12), 30)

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
        p = QPainter(self); W, H = self.width(), self.height()
        r = QRectF(0.5, 0.5, W - (1 if self.edge_right else 0), H - (1 if self.edge_bottom else 0))
        on, enabled = self.isChecked(), self.isEnabled()
        if on and enabled: p.fillRect(QRectF(0, 0, W, H), T.INK)
        elif self.underMouse() and enabled: p.fillRect(QRectF(0, 0, W, H), T.PAPER_HOVER)
        pen = QPen(T.INK if enabled else T.HAIRLINE, 1); p.setPen(pen)
        p.drawLine(QPointF(0.5, 0), QPointF(0.5, H)); p.drawLine(QPointF(0, 0.5), QPointF(W, 0.5))
        if self.edge_right: p.drawLine(QPointF(W - 0.5, 0), QPointF(W - 0.5, H))
        if self.edge_bottom: p.drawLine(QPointF(0, H - 0.5), QPointF(W, H - 0.5))
        fg = T.PAPER if (on and enabled) else (T.INK if enabled else T.INK_SOFT)
        f = QFont(self.font()); f.setStrikeOut(not enabled); p.setFont(f)
        if self._number is not None:
            nf = T.font(10, QFont.Weight.Bold); p.setFont(nf); p.setPen(fg)
            p.drawText(QRectF(r.left() + 7, r.top(), 14, r.height()), Qt.AlignmentFlag.AlignVCenter, str(self._number))
            p.setFont(f); p.drawText(r.adjusted(20, 0, 0, 0), Qt.AlignmentFlag.AlignCenter, self.text())
        else:
            p.setPen(fg); p.drawText(r, Qt.AlignmentFlag.AlignCenter, self.text())
        if self.hasFocus():
            p.setPen(QPen(T.AMBER, 2)); p.drawRect(r.adjusted(1.5, 1.5, -1.5, -1.5))


class FieldGroup(QWidget):
    """one exclusive row of printed fields that share their borders"""
    changed = Signal(object)

    def __init__(self, items, numbered=False, parent=None):
        super().__init__(parent)
        row = QHBoxLayout(self); row.setContentsMargins(0, 0, 0, 0); row.setSpacing(0)
        self.group = QButtonGroup(self); self.group.setExclusive(True); self.keys = {}
        for i, (value, text) in enumerate(items):
            k = FieldKey(text, number=(value if numbered else None)); self.keys[value] = k
            k.edge_right = i == len(items) - 1
            self.group.addButton(k); row.addWidget(k, 1)
            k.clicked.connect(lambda _c=False, v=value: self.changed.emit(v))

    def set_value(self, value):
        k = self.keys.get(value)
        if k and not k.isChecked(): k.setChecked(True)


class FieldGrid(QWidget):
    """exclusive fields in an even grid whose rules line up across rows (flight phases)"""
    changed = Signal(object)

    def __init__(self, items, columns=3, numbered=True, parent=None):
        super().__init__(parent)
        from PySide6.QtWidgets import QGridLayout
        g = QGridLayout(self); g.setContentsMargins(0, 0, 0, 0); g.setSpacing(0)
        self.group = QButtonGroup(self); self.group.setExclusive(True); self.keys = {}
        rows = (len(items) + columns - 1) // columns
        for i, (value, text) in enumerate(items):
            r, c = divmod(i, columns)
            k = FieldKey(text, number=(value if numbered else None)); self.keys[value] = k
            k.edge_right = c == columns - 1; k.edge_bottom = r == rows - 1
            self.group.addButton(k); g.addWidget(k, r, c)
            k.clicked.connect(lambda _c=False, v=value: self.changed.emit(v))
        for c in range(columns): g.setColumnStretch(c, 1)

    def set_value(self, value):
        k = self.keys.get(value)
        if k and not k.isChecked(): k.setChecked(True)


def key_row(*keys):
    """action fields side by side sharing their rules"""
    row = QHBoxLayout(); row.setSpacing(0); row.setContentsMargins(0, 0, 0, 0)
    for i, k in enumerate(keys):
        k.edge_right = i == len(keys) - 1; row.addWidget(k, 1)
    return row


class PrintedScale(QSlider):
    """slider printed as a ruled scale with a black index mark"""
    def __init__(self, lo, hi, value, steps=100, parent=None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self._lo, self._hi, self._steps = lo, hi, steps
        self.setRange(0, steps); self.setPageStep(steps // 10); self.setSingleStep(max(1, steps // 50))
        self.setFixedHeight(26); self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_real(value)

    def real(self):
        return self._lo + (self._hi - self._lo) * self.value() / self._steps

    def set_real(self, v):
        self.blockSignals(True)
        self.setValue(round((min(max(v, self._lo), self._hi) - self._lo) / (self._hi - self._lo) * self._steps))
        self.blockSignals(False); self.update()

    def _x(self, frac):
        return 6 + frac * (self.width() - 12)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.setValue(round(min(max((e.position().x() - 6) / (self.width() - 12), 0), 1) * self._steps)); self.setSliderDown(True)
        e.accept()

    def mouseMoveEvent(self, e):
        if self.isSliderDown():
            self.setValue(round(min(max((e.position().x() - 6) / (self.width() - 12), 0), 1) * self._steps))
        e.accept()

    def mouseReleaseEvent(self, e):
        self.setSliderDown(False); e.accept()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        h = self.height(); base = h - 7
        frac = self.value() / self._steps
        for i in range(41):                                                         # ruled scale
            x = round(self._x(i / 40)) + 0.5
            tall = 9 if i % 10 == 0 else (6 if i % 5 == 0 else 3)
            p.setPen(QPen(T.INK if i / 40 <= frac + 1e-6 else T.HAIRLINE.darker(115), 1))
            p.drawLine(QPointF(x, base), QPointF(x, base - tall))
        p.setPen(QPen(T.INK, 1)); p.drawLine(QPointF(self._x(0), base + 0.5), QPointF(self._x(1), base + 0.5))
        x = self._x(frac)                                                           # index mark
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(T.INK)
        tri = QPainterPath(); tri.moveTo(x - 5, base + 7); tri.lineTo(x + 5, base + 7); tri.lineTo(x, base + 1); tri.closeSubpath()
        p.drawPath(tri); p.drawRect(QRectF(x - 1, 2, 2, base - 1))
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(T.AMBER, 2)); p.drawRect(QRectF(x - 7, 1, 14, h - 2))


class LevelMeter(QWidget):
    """microphone level printed as a row of cells; cells above -12 dBFS print amber"""
    def __init__(self, parent=None):
        super().__init__(parent); self.setFixedHeight(14); self._v = 0.0; self._peak = 0.0
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_level(self, frac):
        self._v = frac; self._peak = max(frac, self._peak - 0.02); self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        n = 40; gap = 2; w = (self.width() - gap * (n - 1)) / n
        lit = round(self._v * n); peak = round(self._peak * n)
        for i in range(n):
            x = i * (w + gap); r = QRectF(x, 1, w, self.height() - 2)
            hot = i >= n * 0.8
            if i < lit: p.fillRect(r, T.AMBER if hot else T.INK)
            elif i == peak - 1 and peak > lit: p.fillRect(r, T.INK_SOFT)
            else: p.fillRect(QRectF(x, self.height() - 4, w, 2), T.HAIRLINE)


class CheckField(QAbstractButton):
    """printed tick box  [X]  label"""
    def __init__(self, text, parent=None):
        super().__init__(parent); self.setText(text); self.setCheckable(True); self.setAccessibleName(text)
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFont(T.font(12, QFont.Weight.Normal, 0.3, caps=False)); self.setMinimumHeight(24)
        sp = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred); sp.setHeightForWidth(True); self.setSizePolicy(sp)

    def _text_rect(self, w):
        return self.fontMetrics().boundingRect(0, 0, max(w - 24, 40), 10000, Qt.TextFlag.TextWordWrap, self.text())

    def hasHeightForWidth(self): return True

    def heightForWidth(self, w):
        return max(24, self._text_rect(w).height() + 6)

    def sizeHint(self):
        from PySide6.QtCore import QSize
        return QSize(200, self.heightForWidth(200))

    def minimumSizeHint(self):
        from PySide6.QtCore import QSize
        return QSize(120, 24)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        enabled = self.isEnabled(); box = QRectF(0.5, 5.5, 14, 14)
        p.setPen(QPen(T.INK if enabled else T.HAIRLINE, 1)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRect(box)
        if self.isChecked():
            p.setPen(QPen(T.INK if enabled else T.INK_SOFT, 1.8))
            p.drawLine(box.topLeft() + QPointF(3.5, 3.5), box.bottomRight() - QPointF(3.5, 3.5))
            p.drawLine(QPointF(box.right() - 3.5, box.top() + 3.5), QPointF(box.left() + 3.5, box.bottom() - 3.5))
        if self.hasFocus():
            p.setPen(QPen(T.AMBER, 2)); p.drawRect(box.adjusted(-2, -2, 2, 2))
        f = QFont(self.font()); f.setStrikeOut(not enabled); p.setFont(f)
        p.setPen(T.INK if enabled else T.INK_SOFT)
        p.drawText(QRectF(24, 3, self.width() - 24, self.height() - 3), Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap, self.text())


class Errata(QWidget):
    """red rubber stamp for problems, black print for notes"""
    def __init__(self, parent=None):
        super().__init__(parent); self._text = ""; self._level = "info"
        self.setFont(T.font(12, QFont.Weight.Medium, 0.3, caps=False))
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(12 + 4 * self.fontMetrics().lineSpacing())

    def set_message(self, text, level):
        self._text, self._level = text, level; self.update()

    def _lines(self, width):
        fm = self.fontMetrics(); words = self._text.split(); lines = []; cur = ""
        for w in words:
            t = (cur + " " + w).strip()
            if fm.horizontalAdvance(t) > width and cur: lines.append(cur); cur = w
            else: cur = t
        if cur: lines.append(cur)
        return lines


    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        stamp = self._level != "info"
        x = 0
        if stamp:
            col = T.ERRATA if self._level == "error" else T.INK
            word = "ERRATA" if self._level == "error" else "NOTE"
            p.save(); p.translate(40, 18); p.rotate(-4)
            r = QRectF(-38, -11, 76, 22)
            p.setPen(QPen(col, 1.6)); p.drawRect(r); p.setFont(T.font(11, QFont.Weight.Bold, 2)); p.drawText(r, Qt.AlignmentFlag.AlignCenter, word)
            p.restore(); x = 96
        p.setFont(self.font()); p.setPen(T.ERRATA if self._level == "error" else T.INK)
        y = 7 + self.fontMetrics().ascent()
        for line in self._lines(self.width() - x):
            p.drawText(x, y, line); y += self.fontMetrics().lineSpacing()


class PrintLog(QWidget):
    """the newest lines the printer has put out; a new line prints character by character"""
    def __init__(self, lines=3, parent=None):
        super().__init__(parent); self._lines = []; self._max = lines; self._typed = 0
        self.setFont(T.font(11, QFont.Weight.Normal, 0.6))
        self.setFixedHeight(self.fontMetrics().lineSpacing() * lines + 4)
        self._timer = QTimer(self); self._timer.setInterval(22); self._timer.timeout.connect(self._step)

    def print_line(self, text):
        if self._lines and self._lines[-1] == text: return
        self._lines = (self._lines + [text])[-self._max:]; self._typed = 0; self._timer.start()

    def _step(self):
        self._typed += 1
        if self._typed >= len(self._lines[-1]): self._timer.stop()
        self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setFont(self.font()); fm = self.fontMetrics()
        y = self.height() - 2 - fm.descent() - (len(self._lines) - 1) * fm.lineSpacing()
        for i, line in enumerate(self._lines):
            last = i == len(self._lines) - 1
            p.setPen(T.INK if last else T.INK_SOFT)
            shown = line[:self._typed] if (last and self._timer.isActive()) else line
            p.drawText(0, y, fm.elidedText(shown, Qt.TextElideMode.ElideRight, self.width()))
            y += fm.lineSpacing()
