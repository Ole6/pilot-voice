"""Setup assistant, printed as a pre-flight checklist: what is fine, what Readback can do, what to set in Discord."""
import logging
import os
import threading
import time

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QFont, QIcon, QPainter, QPen
from PySide6.QtWidgets import QComboBox, QGridLayout, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from .. import system
from ..audio import is_virtual_cable
from ..i18n import tr
from . import theme as T
from .widgets import CheckField, FieldKey, Housing, HousingKey, PaperSlot, PaperStrip, PrintLog, Rule, label

log = logging.getLogger(__name__)


def check_state():
    devices = system.windows_devices(); all_ = devices["devices"]
    names = {d["id"]: d["name"] for d in all_}
    return {
        "cable": any(d["flow"] == "render" and "cable input" in d["name"].lower() for d in all_),
        "mic": names.get(devices["default_capture"], ""), "out": names.get(devices["default_render"], ""),
        "real_mics": [d for d in all_ if d["flow"] == "capture" and not is_virtual_cable(d["name"])],
        "real_outs": [d for d in all_ if d["flow"] == "render" and not is_virtual_cable(d["name"])],
        "access": system.microphone_access(), "discord": system.discord_installed(),
    }


class Mark(QWidget):
    """printed status code in a fixed column: OK (black field), MISSING (red stamp), NOTE (hairline box)"""
    def __init__(self):
        super().__init__(); self.setFixedSize(78, 20); self._state = None
        self.setFont(T.font(10, QFont.Weight.Bold, 1.6))

    def set_state(self, state):
        self._state = state; self.setAccessibleName(self._word()); self.update()

    def _word(self):
        return {"ok": tr("ok"), "open": tr("missing"), "note": tr("note")}.get(self._state, "")

    def paintEvent(self, _):
        from PySide6.QtCore import QRectF
        p = QPainter(self); r = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1); p.setFont(self.font())
        if self._state is None:
            p.setPen(QPen(T.HAIRLINE, 1, Qt.PenStyle.DashLine)); p.drawRect(r); return
        if self._state == "ok":
            p.fillRect(r, T.INK); p.setPen(T.PAPER)
        elif self._state == "open":
            p.setPen(QPen(T.ERRATA, 1.4)); p.drawRect(r.adjusted(0.5, 0.5, -0.5, -0.5))
        else:
            p.setPen(QPen(T.INK, 1)); p.drawRect(r)
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, self._word())


class _Bridge(QObject):
    call = Signal(object, tuple)


class SetupWindow(QWidget):
    def __init__(self, on_close=None):
        super().__init__()
        self.on_close = on_close; self._state = {}
        self.bridge = _Bridge(); self.bridge.call.connect(lambda fn, a: fn(*a), Qt.ConnectionType.QueuedConnection)
        self.setWindowTitle(tr("wiz_title")); self.setWindowIcon(QIcon(system.resource("readback.ico")))
        self.setFixedWidth(620); self.resize(620, 800)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._build(); self._refresh()

    def showEvent(self, e):
        super().showEvent(e); T.dark_caption(self); self.setFocus(); self.scroll.verticalScrollBar().setValue(0)

    def post(self, fn, *args):
        self.bridge.call.emit(fn, args)

    def _build(self):
        root = QVBoxLayout(self); root.setContentsMargins(0, 0, 0, 0); root.setSpacing(0)
        head = Housing(); hl = QHBoxLayout(head); hl.setContentsMargins(18, 14, 18, 14)
        t = QLabel(tr("wiz_head")); t.setFont(T.font(13, QFont.Weight.Bold, 2.0)); t.setStyleSheet("color: %s;" % T.ON_HOUSING.name())
        hl.addWidget(t); hl.addStretch(1)
        self.b_close = HousingKey(tr("close")); self.b_close.clicked.connect(self.close); hl.addWidget(self.b_close)
        self.b_run = HousingKey(tr("run"), accent=True); self.b_run.setMinimumWidth(120); self.b_run.clicked.connect(self._run); hl.addWidget(self.b_run)
        root.addWidget(head); root.addWidget(PaperSlot())

        paper = PaperStrip(); pl = QVBoxLayout(paper); pl.setSpacing(0)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); self.scroll = scroll
        scroll.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }")
        body = QWidget(); bl = QVBoxLayout(body); bl.setContentsMargins(0, 0, 8, 0); bl.setSpacing(0)
        scroll.setWidget(body); pl.addWidget(scroll, 1)

        bl.addWidget(label(tr("wiz_intro"), 12, caps=False, wrap=True, spacing=0.2)); bl.addSpacing(18)

        bl.addWidget(Rule(tr("wiz_state"))); bl.addSpacing(10)
        grid = QGridLayout(); grid.setHorizontalSpacing(14); grid.setVerticalSpacing(10)
        self.rows = {}
        for i, k in enumerate(("cable", "mic", "out", "access", "discord")):
            m = Mark(); l = label("…", 12, caps=False, wrap=True, spacing=0.2)
            grid.addWidget(m, i, 0, Qt.AlignmentFlag.AlignTop); grid.addWidget(l, i, 1); self.rows[k] = (m, l)
        grid.setColumnStretch(1, 1); bl.addLayout(grid); bl.addSpacing(22)

        bl.addWidget(Rule(tr("wiz_steps"))); bl.addSpacing(10)
        self.c_cable = CheckField(tr("c_cable")); bl.addWidget(self.c_cable)
        note = label(tr("c_cable_note"), 11, soft=True, caps=False, wrap=True, spacing=0.2); note.setContentsMargins(24, 0, 0, 6); bl.addWidget(note)
        self.c_devices = CheckField(tr("c_devices")); bl.addWidget(self.c_devices); bl.addSpacing(4)
        dev = QGridLayout(); dev.setContentsMargins(24, 0, 0, 0); dev.setHorizontalSpacing(10); dev.setVerticalSpacing(6)
        self.mic_choice, self.out_choice = QComboBox(), QComboBox()
        for r, (key, c) in enumerate((("microphone", self.mic_choice), ("headphones", self.out_choice))):
            dev.addWidget(label(tr(key), 10, soft=True, weight=QFont.Weight.Medium, spacing=1.0), r, 0); dev.addWidget(c, r, 1)
        dev.setColumnStretch(1, 1); bl.addLayout(dev); bl.addSpacing(8)
        self.c_access = CheckField(tr("c_access")); bl.addWidget(self.c_access); bl.addSpacing(22)
        for c in (self.c_cable, self.c_devices, self.c_access):
            c.setMinimumHeight(26)

        bl.addWidget(Rule(tr("discord"))); bl.addSpacing(10)
        steps = label(tr("discord_steps").replace("->", "›"), 12, caps=False, wrap=True, spacing=0.2)
        steps.setTextFormat(Qt.TextFormat.PlainText); bl.addWidget(steps); bl.addSpacing(6)
        bl.addWidget(label(tr("discord_why"), 11, soft=True, caps=False, wrap=True, spacing=0.2)); bl.addSpacing(8)
        row = QHBoxLayout(); b = FieldKey(tr("discord_open"), checkable=False); b.setFixedWidth(b.sizeHint().width() + 16)
        b.clicked.connect(self._open_discord); row.addWidget(b); row.addStretch(1); bl.addLayout(row)
        bl.addStretch(1)

        pl.addSpacing(10); pl.addWidget(Rule(dashed=True)); pl.addSpacing(8)
        self.printlog = PrintLog(4); pl.addWidget(self.printlog)
        root.addWidget(paper, 1)

    # -------------------------------------------------------------- helpers
    def _log(self, text):
        self.post(self.printlog.print_line, text)

    def _open_discord(self):
        try: os.startfile("discord://")
        except OSError: self._log(tr("l_discord"))

    def closeEvent(self, e):
        e.accept()
        if self.on_close: self.on_close()

    def _refresh(self):
        threading.Thread(target=lambda: self.post(self._show, check_state()), daemon=True).start()

    def _show(self, s):
        self._state = s
        self.printlog.print_line("%s  %s" % (time.strftime("%H%MZ", time.gmtime()), tr("l_checked")))

        def row(key, ok, text, soft=False):
            m, l = self.rows[key]; m.set_state("ok" if ok else ("note" if soft else "open")); l.setText(text)
        row("cable", s["cable"], tr("s_cable"))
        row("mic", bool(s["mic"]) and not is_virtual_cable(s["mic"]), tr("s_mic").format(s["mic"] or tr("none")))
        row("out", bool(s["out"]) and not is_virtual_cable(s["out"]), tr("s_out").format(s["out"] or tr("none")))
        row("access", s["access"] == "allowed", tr("s_access"))
        row("discord", s["discord"], tr("s_discord"), soft=True)
        for combo, items, current in ((self.mic_choice, s["real_mics"], s["mic"]), (self.out_choice, s["real_outs"], s["out"])):
            names = [d["name"] for d in items]; combo.clear(); combo.addItems(names)
            if names: combo.setCurrentText(current if current in names else names[0])
        # suggest only what is really missing
        self.c_cable.setChecked(not s["cable"]); self.c_cable.setEnabled(not s["cable"])
        self.c_devices.setChecked(is_virtual_cable(s["mic"]) or is_virtual_cable(s["out"]) or not s["mic"])
        self.c_access.setChecked(s["access"] == "denied"); self.c_access.setEnabled(s["access"] != "policy")

    # -------------------------------------------------------------- run
    def _run(self):
        self.b_run.setEnabled(False)
        job = dict(cable=self.c_cable.isChecked() and self.c_cable.isEnabled(), devices=self.c_devices.isChecked(),
                   access=self.c_access.isChecked() and self.c_access.isEnabled(),
                   mic=self.mic_choice.currentText(), out=self.out_choice.currentText())

        def work():
            self._log(tr("l_start")); did = False
            try:
                if job["cable"]:
                    did = True; self._log(tr("l_cable"))
                    setup = system.download_vb_cable()
                    if not system.signed_by_vb_audio(setup): raise RuntimeError(tr("l_sig"))
                    self._log(tr("l_cable2")); system.run_vb_cable_setup(setup)
                    self._log(tr("l_cable_ok") if check_state()["cable"] else tr("l_cable_failed"))
                    job["devices"] = True                   # VB-Cable likes to make itself the default device: undo that
                if job["devices"]:
                    did = True; now = check_state()
                    for name, items, word in ((job["mic"], now["real_mics"], tr("microphone")), (job["out"], now["real_outs"], tr("headphones"))):
                        match = [d for d in items if d["name"] == name] or items[:1]
                        if match:
                            system.set_default_device(match[0]["id"]); self._log(tr("l_device").format(word, match[0]["name"]))
                if job["access"]:
                    did = True
                    if system.microphone_access() == "policy": self._log(tr("l_access_policy"))
                    else: system.allow_microphone(); self._log(tr("l_access"))
                self._log(tr("l_done") if did else tr("l_nothing"))
            except Exception as e:
                log.exception("setup step failed"); self._log(tr("l_error", detail=e))
            self.post(self.b_run.setEnabled, True); self._refresh()
        threading.Thread(target=work, name="SetupAssistant", daemon=True).start()
