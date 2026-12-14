"""Draws the Pilot Voice app icon: a speech bubble with voice bars (16-40 px use simplified versions). Usage: py tools/make_icon.py <outdir>"""
import sys
from PySide6.QtGui import QGuiApplication, QImage, QPainter, QColor, QLinearGradient, QPainterPath, QPen
from PySide6.QtCore import QRectF, QPointF, Qt
app = QGuiApplication([])
out = sys.argv[1]
NAVY = QColor("#0E2F5C"); ACC = QColor("#2A8FE0")

def draw(size):
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied); img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.scale(size / 256, size / 256)
    tiny, small = size <= 20, size <= 40
    r = QRectF(2, 2, 252, 252) if small else QRectF(8, 8, 240, 240)
    plate = QPainterPath(); plate.addRoundedRect(r, 54, 54)
    g = QLinearGradient(r.topLeft(), r.bottomRight()); g.setColorAt(0, QColor("#2272C9")); g.setColorAt(1, QColor("#0A2142"))
    p.fillPath(plate, g)
    if not small:
        hl = QLinearGradient(QPointF(0, r.top()), QPointF(0, r.center().y()))
        hl.setColorAt(0, QColor(255, 255, 255, 38)); hl.setColorAt(1, QColor(255, 255, 255, 0)); p.fillPath(plate, hl)
        p.setPen(QPen(QColor(255, 255, 255, 46), 2)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawPath(plate)
    # speech bubble
    b = QRectF(48, 60, 160, 116) if not small else QRectF(34, 50, 188, 136)
    rad = 38 if not small else 40
    bubble = QPainterPath(); bubble.addRoundedRect(b, rad, rad)
    tail = QPainterPath()
    tx = b.left() + (40 if not small else 44)
    d = 30 if not small else 38
    tail.moveTo(tx - 6, b.bottom() - 12); tail.lineTo(tx - 6, b.bottom() + d - 6)
    tail.quadTo(tx - 6, b.bottom() + d, tx, b.bottom() + d - 4)
    tail.lineTo(tx + 38, b.bottom() - 12); tail.closeSubpath()
    bubble = bubble.united(tail)
    if not small:
        p.save(); p.translate(0, 6); p.fillPath(bubble, QColor(0, 0, 0, 60)); p.restore()
    p.fillPath(bubble, QColor("#FFFFFF"))
    # voice bars, centre one in the accent blue
    bars = [0.30, 0.62, 1.0, 0.62, 0.30] if not small else ([0.5, 1.0, 0.5] if tiny else [0.42, 0.78, 1.0, 0.78, 0.42][1:4])
    bw = 15 if not small else (30 if tiny else 24)
    gap = 12 if not small else (20 if tiny else 16)
    maxh = 76 if not small else 96
    total = len(bars) * bw + (len(bars) - 1) * gap; x = b.center().x() - total / 2; cy = b.center().y()
    for i, h in enumerate(bars):
        hh = maxh * h; col = ACC if i == len(bars) // 2 else NAVY
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(col); p.drawRoundedRect(QRectF(x, cy - hh / 2, bw, hh), bw / 2, bw / 2); x += bw + gap
    p.end(); return img

sizes = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256]
for s in sizes: draw(s).save(f"{out}/d_{s}.png")
sheet = QImage(980, 420, QImage.Format.Format_ARGB32_Premultiplied); sheet.fill(QColor("#1C1C1C"))
p = QPainter(sheet); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.drawImage(24, 24, draw(256))
for row, bg in enumerate(("#202020", "#F3F3F3")):
    y = 300 + row * 58; p.fillRect(QRectF(0, y, 980, 54), QColor(bg)); x = 24
    for s in (48, 40, 32, 24, 20, 16): p.drawImage(x, int(y + (54 - s) / 2), draw(s)); x += s + 34
x = 320
for s in (128, 96, 64): p.drawImage(x, 24 + (256 - s) // 2, draw(s)); x += s + 40
p.end(); sheet.save(f"{out}/d_sheet.png")
