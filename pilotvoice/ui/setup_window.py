"""Setup assistant: a step-by-step guide (welcome, cable, devices, microphone access, Discord, test).
Each step says what it is for, shows the current state and offers one action. The window closes when done."""
import logging
import os
import threading

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QStackedWidget, QVBoxLayout, QWidget

from .. import system
from ..audio import is_virtual_cable
from ..i18n import tr
from . import theme as T
from .widgets import (Card, ComboBox, Divider, InfoBar, SettingRow, StepIndicator, button, caption, label, slide_in,
                      title)

log = logging.getLogger(__name__)
STEPS = 5          # numbered steps after the welcome page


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


class _Bridge(QObject):
    call = Signal(object, tuple)


def _numbered(n, text):
    row = QHBoxLayout(); row.setSpacing(12)
    badge = QLabel(str(n)); badge.setFixedSize(24, 24); badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
    badge.setFont(T.font(12, QFont.Weight.DemiBold))
    badge.setStyleSheet("background: #3A3A3A; color: #FFFFFF; border-radius: 12px;")
    row.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop); l = label(text, 14, wrap=True); row.addWidget(l, 1)
    return row


class SetupWindow(QWidget):
    def __init__(self, main=None, on_close=None):
        super().__init__()
        self.main = main; self.on_close = on_close; self._state = None; self._busy = False
        self.bridge = _Bridge(); self.bridge.call.connect(lambda fn, a: fn(*a), Qt.ConnectionType.QueuedConnection)
        self.setWindowTitle(tr("wiz_title")); self.setWindowIcon(QIcon(system.resource("pilotvoice.ico")))
        self.setAutoFillBackground(True)
        pal = self.palette(); pal.setColor(self.backgroundRole(), T.BG); self.setPalette(pal)
        self.setFixedSize(560, 620)
        self._build(); self._go(0); self._refresh()

    def post(self, fn, *args):
        self.bridge.call.emit(fn, args)

    def showEvent(self, e):
        super().showEvent(e); T.dark_caption(self); self.b_next.setFocus()

    # -------------------------------------------------------------- layout
    def _build(self):
        root = QVBoxLayout(self); root.setContentsMargins(28, 24, 28, 20); root.setSpacing(0)
        self.steps = StepIndicator(STEPS); root.addWidget(self.steps); root.addSpacing(14)
        self.body = QWidget(); body = QVBoxLayout(self.body); body.setContentsMargins(0, 0, 0, 0); body.setSpacing(0)
        self.step_no = caption("", False); body.addWidget(self.step_no); body.addSpacing(2)
        self.heading = title(""); body.addWidget(self.heading); body.addSpacing(6)
        self.lead = label("", 14, T.TEXT_2, wrap=True); body.addWidget(self.lead); body.addSpacing(18)

        self.pages = QStackedWidget()
        for build in (self._p_welcome, self._p_cable, self._p_devices, self._p_access, self._p_discord, self._p_test):
            self.pages.addWidget(build())
        body.addWidget(self.pages, 1)
        root.addWidget(self.body, 1)

        foot = QHBoxLayout(); foot.setSpacing(8)
        self.b_cancel = button(tr("wiz_later")); self.b_cancel.clicked.connect(self.close); foot.addWidget(self.b_cancel)
        foot.addStretch(1)
        self.b_back = button(tr("back")); self.b_back.clicked.connect(lambda: self._go(self.pages.currentIndex() - 1))
        self.b_next = button(tr("next"), accent=True); self.b_next.setMinimumWidth(120); self.b_next.clicked.connect(self._next)
        foot.addWidget(self.b_back); foot.addWidget(self.b_next)
        root.addSpacing(12); root.addLayout(foot)

    def _page(self):
        w = QWidget(); v = QVBoxLayout(w); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(12)
        return w, v

    def _p_welcome(self):
        w, v = self._page(); card = Card(spacing=14)
        for i in range(1, STEPS + 1): card.box.addLayout(_numbered(i, tr("wiz_s%d_title" % i)))
        v.addWidget(card); v.addWidget(caption(tr("wiz_welcome_note"))); v.addStretch(1)
        return w

    def _p_cable(self):
        w, v = self._page()
        self.i_cable = InfoBar(); v.addWidget(self.i_cable)
        row = QHBoxLayout(); self.b_cable = button(tr("c_cable_btn"), accent=True); self.b_cable.clicked.connect(self._install_cable)
        row.addWidget(self.b_cable); row.addStretch(1); v.addLayout(row)
        v.addWidget(caption(tr("c_cable_note"))); v.addStretch(1)
        return w

    def _p_devices(self):
        w, v = self._page()
        self.i_devices = InfoBar(); v.addWidget(self.i_devices)
        card = Card(spacing=10)
        self.mic_choice, self.out_choice = ComboBox(), ComboBox()
        for c in (self.mic_choice, self.out_choice): c.setFixedWidth(300)
        card.box.addWidget(SettingRow(tr("microphone"), self.mic_choice)); card.box.addWidget(Divider())
        card.box.addWidget(SettingRow(tr("headphones"), self.out_choice))
        v.addWidget(card); v.addWidget(caption(tr("wiz_devices_note"))); v.addStretch(1)
        return w

    def _p_access(self):
        w, v = self._page()
        self.i_access = InfoBar(); v.addWidget(self.i_access)
        row = QHBoxLayout(); self.b_access = button(tr("c_access_btn"), accent=True); self.b_access.clicked.connect(self._allow_access)
        row.addWidget(self.b_access); row.addStretch(1); v.addLayout(row); v.addStretch(1)
        return w

    def _p_discord(self):
        w, v = self._page(); card = Card(spacing=10)
        grid = QGridLayout(); grid.setHorizontalSpacing(16); grid.setVerticalSpacing(10)
        for r, (k, val) in enumerate(((tr("d_input"), "CABLE Output (VB-Audio Virtual Cable)"), (tr("d_mode"), tr("d_mode_v")),
                                      (tr("d_delay"), "300 – 600 ms"), (tr("d_noise"), tr("d_off")), (tr("d_echo"), tr("d_off")))):
            grid.addWidget(label(k, 14, T.TEXT_2, wrap=True), r, 0); grid.addWidget(label(val, 14, weight=QFont.Weight.DemiBold, wrap=True), r, 1)
        grid.setColumnStretch(1, 1); grid.setColumnMinimumWidth(0, 170)
        card.box.addWidget(caption(tr("d_where"), False)); card.box.addLayout(grid); v.addWidget(card)
        row = QHBoxLayout(); b = button(tr("discord_open")); b.clicked.connect(self._open_discord); row.addWidget(b); row.addStretch(1)
        v.addLayout(row); self.discord_msg = caption(""); v.addWidget(self.discord_msg)
        v.addWidget(caption(tr("discord_why"))); v.addStretch(1)
        return w

    def _p_test(self):
        w, v = self._page()
        row = QHBoxLayout(); self.b_test = button(tr("voice_test").rstrip(" .…"), accent=True); self.b_test.clicked.connect(self._test)
        row.addWidget(self.b_test); row.addStretch(1); v.addLayout(row)
        self.test_status = label(tr("test_intro"), 14, T.TEXT_2, wrap=True); v.addWidget(self.test_status)
        v.addSpacing(6); card = Card(spacing=10)
        card.box.addWidget(label(tr("wiz_test_tip_title"), 14, weight=QFont.Weight.DemiBold))
        card.box.addWidget(label(tr("wiz_test_tip"), 14, T.TEXT_2, wrap=True)); v.addWidget(card)
        v.addStretch(1)
        return w

    # -------------------------------------------------------------- navigation
    def _go(self, i):
        i = max(0, min(self.pages.count() - 1, i)); old = self.pages.currentIndex(); self.pages.setCurrentIndex(i)
        if old != i and self.isVisible(): slide_in(self.body, dx=28 if i > old else -28)
        if i == 0:
            self.step_no.setText(""); self.steps.set_step(-1)
            self.heading.setText(tr("wiz_head")); self.lead.setText(tr("wiz_welcome"))
        else:
            self.step_no.setText(tr("wiz_step", n=i, total=STEPS)); self.steps.set_step(i - 1)
            self.heading.setText(tr("wiz_s%d_title" % i)); self.lead.setText(tr("wiz_s%d_lead" % i))
        self.b_back.setVisible(i > 0)
        self.b_next.setText(tr("wiz_start") if i == 0 else tr("wiz_finish") if i == STEPS else tr("next"))
        self._update_buttons(); self.b_next.setFocus()

    def _next(self):
        i = self.pages.currentIndex()
        if i == STEPS:
            self.close(); return
        if i == 2 and self._state and self._devices_need_change():
            self._apply_devices(then=lambda: self._go(3)); return
        self._go(i + 1)

    def _update_buttons(self):
        for b in (self.b_next, self.b_back, self.b_cable, self.b_access): b.setEnabled(not self._busy)

    def _set_busy(self, busy):
        self._busy = busy; self._update_buttons()

    def closeEvent(self, e):
        e.accept()
        if self.on_close: self.on_close()

    # -------------------------------------------------------------- state
    def _refresh(self):
        threading.Thread(target=lambda: self.post(self._show, check_state()), daemon=True).start()

    def _show(self, s):
        self._state = s
        if s["cable"]: self.i_cable.show_message(tr("s_cable"), "success"); self.b_cable.hide()
        else: self.i_cable.show_message(tr("s_cable_missing"), "warn"); self.b_cable.show()

        for combo, items, current in ((self.mic_choice, s["real_mics"], s["mic"]), (self.out_choice, s["real_outs"], s["out"])):
            names = [d["name"] for d in items]; combo.clear(); combo.addItems(names)
            if names: combo.setCurrentText(current if current in names else names[0])
        if self._devices_need_change(): self.i_devices.show_message(tr("s_devices_fix"), "warn")
        else: self.i_devices.show_message(tr("s_devices_ok"), "success")

        a = s["access"]
        if a == "allowed": self.i_access.show_message(tr("s_access"), "success"); self.b_access.hide()
        elif a == "policy": self.i_access.show_message(tr("l_access_policy"), "error"); self.b_access.hide()
        else: self.i_access.show_message(tr("s_access_denied"), "warn"); self.b_access.show()

    def _devices_need_change(self):
        s = self._state
        return (not s["mic"] or is_virtual_cable(s["mic"]) or is_virtual_cable(s["out"])
                or (self.mic_choice.currentText() and self.mic_choice.currentText() != s["mic"])
                or (self.out_choice.currentText() and self.out_choice.currentText() != s["out"]))

    # -------------------------------------------------------------- actions (worker threads)
    def _run(self, work, then=None):
        self._set_busy(True)

        def run():
            try: work()
            except Exception as e:
                log.exception("setup step failed"); self.post(self._error, str(e))
            self.post(self._set_busy, False); self.post(lambda: self._refresh())
            if then: self.post(then)
        threading.Thread(target=run, name="SetupAssistant", daemon=True).start()

    def _error(self, detail):
        page = self.pages.currentIndex()
        bar = {1: self.i_cable, 2: self.i_devices, 3: self.i_access}.get(page)
        if bar: bar.show_message(tr("l_error", detail=detail), "error")

    def _install_cable(self):
        self.i_cable.show_message(tr("l_cable"), "info")

        def work():
            setup = system.download_vb_cable()
            if not system.signed_by_vb_audio(setup): raise RuntimeError(tr("l_sig"))
            self.post(self.i_cable.show_message, tr("l_cable2"), "info")
            system.run_vb_cable_setup(setup)
            if not check_state()["cable"]: raise RuntimeError(tr("l_cable_failed"))
            now = check_state()                                     # VB-Cable likes to become the default device: undo that
            for items, cur in ((now["real_mics"], now["mic"]), (now["real_outs"], now["out"])):
                if is_virtual_cable(cur) and items: system.set_default_device(items[0]["id"])
        self._run(work)

    def _apply_devices(self, then=None):
        mic, out = self.mic_choice.currentText(), self.out_choice.currentText()
        s = self._state

        def work():
            for name, items in ((mic, s["real_mics"]), (out, s["real_outs"])):
                match = [d for d in items if d["name"] == name] or items[:1]
                if match: system.set_default_device(match[0]["id"])
        self._run(work, then)

    def _allow_access(self):
        self._run(system.allow_microphone)

    def _open_discord(self):
        try: os.startfile("discord://"); self.discord_msg.setText("")
        except OSError: self.discord_msg.setText(tr("l_discord"))

    def _test(self):
        if self.main: self.main.start_voice_test(self.test_status, self.b_test)
