"""Main window in the Windows 11 style: selector bar (Radio / Sound / Settings), cards with setting rows,
an info bar for problems and a pin that keeps the window above all others."""
import logging
import math
import os
import webbrowser

from PySide6.QtCore import QEasingCurve, QObject, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QAction, QActionGroup, QFont, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QComboBox, QGridLayout, QHBoxLayout, QMenu, QScrollArea, QStackedWidget,
                               QSystemTrayIcon, QVBoxLayout, QWidget)

from .. import APP_NAME, PROJECT_URL, __version__, i18n, system
from ..audio import AudioError, AudioPipeline, list_devices, voice_test
from ..engine import RadioEngine
from ..i18n import tr
from ..keyboard import KeyWatcher, PushToTalkDetector
from ..settings import Settings, data_dir
from . import theme as T
from .widgets import (Card, Divider, IconToggle, InfoBar, KeyCap, LevelMeter, Segmented, SelectorBar, SettingRow, Slider,
                      StatusDot, ToggleSwitch, button, caption, label, subtitle)

log = logging.getLogger("pilotvoice")
SOUND_DEFAULTS = Settings()
WIDTH = 470


class Bridge(QObject):
    """runs callables on the UI thread when posted from audio, key or instance threads"""
    call = Signal(object, tuple)

    def __init__(self):
        super().__init__(); self.call.connect(lambda fn, args: fn(*args), Qt.ConnectionType.QueuedConnection)


def _scroll(page):
    s = QScrollArea(); s.setWidgetResizable(True); s.setFrameShape(QScrollArea.Shape.NoFrame)
    s.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); s.setWidget(page)
    return s


def _page():
    w = QWidget(); v = QVBoxLayout(w); v.setContentsMargins(16, 4, 16, 16); v.setSpacing(8)
    return w, v


def _section(v, text):
    v.addSpacing(10); v.addWidget(subtitle(text)); v.addSpacing(2)


class MainWindow(QWidget):
    def __init__(self, settings: Settings, minimized=False, open_setup=False):
        super().__init__()
        self.s = settings
        self.engine = RadioEngine(settings.role, settings.aircraft, settings.phase)
        settings.apply_to(self.engine)
        self.pipeline = AudioPipeline(self.engine)
        self.detector = PushToTalkDetector(settings.ptt_key, settings.ptt_key_fixed)
        self.bridge = Bridge()
        self.keys = KeyWatcher(self.detector, lambda: self.engine.speaking, self._on_ptt, self._on_key_event, self._on_hotkey)
        self.keys.hotkeys_enabled = settings.hotkeys
        self._ptt_count = 0; self._message_level = "info"; self._message_key = None; self._fault_output = False
        self._setup = None; self._tray_notice_shown = False; self._quitting = False; self._status = None
        self._save_timer = QTimer(self, singleShot=True, interval=600); self._save_timer.timeout.connect(self._save_now)

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(system.resource("pilotvoice.ico")))
        self.setAutoFillBackground(True)
        pal = self.palette(); pal.setColor(self.backgroundRole(), T.BG); self.setPalette(pal)
        self.setFixedWidth(WIDTH); self.setMinimumHeight(520); self.resize(WIDTH, 760)
        self._build()
        self._create_tray()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, settings.always_on_top)

        self.keys.start()
        self.start_audio()
        self._ticker = QTimer(self, interval=80); self._ticker.timeout.connect(self._tick); self._ticker.start()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        if not (minimized and self.tray): self.show_window()
        if open_setup or (not settings.setup_offered and self._message_key == "err_no_cable"):
            settings.setup_offered = True; settings.save()
            QTimer.singleShot(300, self.open_setup)

    def post(self, fn, *args):
        self.bridge.call.emit(fn, args)

    # ================================================================== layout
    def _build(self):
        root = QVBoxLayout(self); root.setContentsMargins(0, 8, 0, 0); root.setSpacing(0)

        top = QHBoxLayout(); top.setContentsMargins(12, 0, 12, 0)
        self.nav = SelectorBar([tr("tab_radio"), tr("tab_sound"), tr("tab_settings")])
        self.nav.changed.connect(self._show_section); top.addWidget(self.nav); top.addStretch(1)
        self.pin = IconToggle(T.I_PIN, T.I_PINNED, tr("pin_tip")); self.pin.setChecked(self.s.always_on_top)
        self.pin.toggled.connect(self.set_on_top); top.addWidget(self.pin)
        root.addLayout(top)
        for i in range(3):
            QShortcut(QKeySequence("Ctrl+%d" % (i + 1)), self).activated.connect(lambda n=i: self._show_section(n))
        QShortcut(QKeySequence("Ctrl+T"), self).activated.connect(self.pin.toggle)

        bar = QHBoxLayout(); bar.setContentsMargins(16, 8, 16, 0)
        self.info = InfoBar(); bar.addWidget(self.info); root.addLayout(bar)

        self.stack = QStackedWidget()
        for page in (self._radio(), self._sound(), self._settings()): self.stack.addWidget(_scroll(page))
        root.addWidget(self.stack, 1)
        self._show_section(0); self._update_role_widgets()

    def _radio(self):
        w, v = _page(); s = self.s

        status = Card(); row = QHBoxLayout(); row.setSpacing(12); status.box.addLayout(row)
        self.dot = StatusDot(); row.addWidget(self.dot)
        col = QVBoxLayout(); col.setSpacing(0)
        self.status_title = label("", 16, weight=QFont.Weight.DemiBold); col.addWidget(self.status_title)
        self.status_sub = caption(""); col.addWidget(self.status_sub)
        row.addLayout(col, 1)
        self.power = ToggleSwitch(tr("on"), tr("off")); self.power.setAccessibleName(tr("tab_radio"))
        self.power.clicked.connect(self.toggle_power); row.addWidget(self.power)
        v.addWidget(status)

        _section(v, tr("flight"))
        card = Card(spacing=10)
        self.f_role = Segmented([("pilot", tr("role_pilot")), ("atc", tr("role_atc"))]); self.f_role.setFixedWidth(210)
        self.f_role.set_value(s.role); self.f_role.changed.connect(self.set_role)
        card.box.addWidget(SettingRow(tr("role"), self.f_role))
        self.f_aircraft = Segmented([("airliner", tr("airliner")), ("cessna", tr("cessna"))]); self.f_aircraft.setFixedWidth(210)
        self.f_aircraft.set_value(s.aircraft); self.f_aircraft.changed.connect(self.set_aircraft)
        self.r_aircraft = SettingRow(tr("aircraft"), self.f_aircraft); card.box.addWidget(self.r_aircraft)
        card.box.addWidget(Divider())
        self.l_phase = label(tr("phase"), 14); card.box.addWidget(self.l_phase)
        self.f_phase = Segmented([(p, tr("phase_%d" % p)) for p in range(1, 7)], columns=3)
        self.f_phase.set_value(s.phase); self.f_phase.changed.connect(self.set_phase); card.box.addWidget(self.f_phase)
        self.atc_note = caption(tr("atc_hint")); card.box.addWidget(self.atc_note)
        v.addWidget(card)

        _section(v, tr("ptt"))
        card = Card(spacing=12)
        teach = button(tr("ptt_learn")); teach.clicked.connect(self.teach_key)
        self.r_ptt = SettingRow(tr("ptt_key"), teach, description=" "); card.box.addWidget(self.r_ptt)
        card.box.addWidget(Divider())
        lv = QHBoxLayout(); lv.setSpacing(14)
        lv.addWidget(label(tr("input_level"), 14)); self.level = LevelMeter(); self.level.setAccessibleName(tr("input_level"))
        lv.addWidget(self.level, 1); card.box.addLayout(lv)
        v.addWidget(card)

        _section(v, tr("in_game"))
        card = Card(spacing=8); grid = QGridLayout(); grid.setHorizontalSpacing(6); grid.setVerticalSpacing(8)
        combo = [k.strip() for k in tr("hk_combo").split("+")]
        for r, (digit, what) in enumerate((("0", tr("role_pilot")), ("9", tr("role_atc")), ("1 – 6", tr("phase")),
                                           ("7 / 8", "%s / %s" % (tr("airliner"), tr("cessna"))))):
            for c, k in enumerate(combo + [digit]):
                grid.addWidget(KeyCap(k), r, c)
            grid.addWidget(label(what, 14, T.TEXT_2), r, len(combo) + 1)
        grid.setColumnMinimumWidth(len(combo) + 1, 10); grid.setColumnStretch(len(combo) + 2, 1)
        card.box.addLayout(grid)
        self.hk_note = caption(tr("hotkeys_off")); card.box.addWidget(self.hk_note)
        v.addWidget(card)
        v.addStretch(1)
        return w

    def _slider(self, box, key, lo, hi, value, on_change, fmt, ends=None):
        head = QHBoxLayout(); head.addWidget(label(tr(key), 14)); head.addStretch(1)
        readout = label("", 14, T.TEXT_2); head.addWidget(readout); box.addLayout(head)
        sl = Slider(lo, hi, value); sl.setAccessibleName(tr(key)); box.addWidget(sl)
        if ends:
            e = QHBoxLayout(); e.setContentsMargins(0, 0, 0, 0)
            e.addWidget(caption(ends[0], False)); e.addStretch(1); e.addWidget(caption(ends[1], False)); box.addLayout(e)

        def changed(_v=None):
            readout.setText(fmt(sl.real()))
            if _v is not None: on_change(sl.real())
        sl.valueChanged.connect(changed); changed(); sl.refresh = changed
        return sl

    def _sound(self):
        w, v = _page(); s = self.s
        tone = lambda x: ("%+.1f" % (round(x * 2) / 2)).replace("+0.0", "0") if abs(x) >= 0.25 else "0"
        db = lambda x: "%d dB" % round(x)
        pct = lambda x: "%d %%" % round(x * 100)
        dark = (tr("darker"), tr("brighter"))

        _section(v, tr("voice"))
        c1 = Card(spacing=4)
        self.scales = {
            "pilot_tone": self._slider(c1.box, "tone_pilot", -4, 4, s.pilot_tone, lambda x: self._set_tone("pilot", x), tone, dark)}
        c1.box.addSpacing(10)
        self.scales["atc_tone"] = self._slider(c1.box, "tone_atc", -4, 4, s.atc_tone, lambda x: self._set_tone("atc", x), tone, dark)
        v.addWidget(c1)

        _section(v, tr("noise"))
        c2 = Card(spacing=4)
        for i, (name, key, lo, hi, fn, fmt) in enumerate((
                ("atc_noise_db", "atc_noise", -50, -24, self._set_atc_noise, db),
                ("squelch_volume", "squelch", 0, 2, self._set_squelch, pct),
                ("cockpit_noise", "cockpit", 0, 1, lambda x: self._set_engine("cockpit_noise", x), pct),
                ("radio_noise", "radio_noise", 0, 1, lambda x: self._set_engine("radio_noise", x), pct),
                ("peiker_volume", "peiker", 0, 1.5, lambda x: self._set_engine("peiker_volume", x),
                 lambda x: tr("off") if x < 0.005 else pct(x)))):
            if i: c2.box.addSpacing(8)
            self.scales[name] = self._slider(c2.box, key, lo, hi, getattr(s, name), fn, fmt)
        v.addWidget(c2)

        _section(v, tr("output_level"))
        c3 = Card(spacing=4)
        self.scales["volume"] = self._slider(c3.box, "volume", 0.2, 1.5, s.volume, lambda x: self._set_engine("volume", x), pct)
        v.addWidget(c3)

        v.addSpacing(10)
        row = QHBoxLayout(); row.setSpacing(8)
        self.b_test = button(tr("voice_test").rstrip(" .…"), accent=True); self.b_test.clicked.connect(self.start_voice_test)
        reset = button(tr("reset_sound")); reset.clicked.connect(self._reset_sound)
        row.addWidget(self.b_test); row.addWidget(reset); row.addStretch(1); v.addLayout(row)
        self.test_status = caption(tr("test_intro")); v.addWidget(self.test_status)
        v.addStretch(1)
        return w

    def _settings(self):
        w, v = _page()
        _section(v, tr("devices"))
        card = Card(spacing=10)
        self.mic_combo = QComboBox(); self.out_combo = QComboBox()
        for c in (self.mic_combo, self.out_combo):
            c.setFont(T.font(14)); c.setFixedWidth(220); c.setCursor(Qt.CursorShape.PointingHandCursor)
            c.activated.connect(lambda _i: self._device_changed())
        card.box.addWidget(SettingRow(tr("microphone"), self.mic_combo))
        card.box.addWidget(Divider())
        card.box.addWidget(SettingRow(tr("output"), self.out_combo, description=tr("device_hint")))
        self._fill_devices()
        v.addWidget(card)

        _section(v, tr("window_start"))
        card = Card(spacing=10)
        self.c_autostart = ToggleSwitch(tr("on"), tr("off")); self.c_autostart.setChecked(system.autostart_enabled())
        self.c_minimized = ToggleSwitch(tr("on"), tr("off")); self.c_minimized.setChecked(self.s.start_minimized)
        self.c_tray = ToggleSwitch(tr("on"), tr("off")); self.c_tray.setChecked(self.s.close_to_tray)
        self.c_top = ToggleSwitch(tr("on"), tr("off")); self.c_top.setChecked(self.s.always_on_top)
        self.c_hotkeys = ToggleSwitch(tr("on"), tr("off")); self.c_hotkeys.setChecked(self.s.hotkeys)
        self.c_autostart.toggled.connect(self._autostart_changed)
        self.c_top.toggled.connect(self.set_on_top)
        for c in (self.c_minimized, self.c_tray, self.c_hotkeys): c.toggled.connect(self._options_changed)
        rows = ((tr("autostart"), self.c_autostart, None), (tr("start_minimized"), self.c_minimized, None),
                (tr("close_to_tray"), self.c_tray, None), (tr("always_on_top"), self.c_top, tr("always_on_top_desc")),
                (tr("hotkeys_title"), self.c_hotkeys, tr("hotkeys_desc")))
        for i, (text, sw, desc) in enumerate(rows):
            if i: card.box.addWidget(Divider())
            sw.setAccessibleName(text); card.box.addWidget(SettingRow(text, sw, description=desc))
        v.addWidget(card)

        _section(v, tr("general"))
        card = Card(spacing=10)
        self.lang_combo = QComboBox(); self.lang_combo.setFont(T.font(14)); self.lang_combo.setFixedWidth(160)
        self.lang_values = [("auto", tr("lang_auto")), ("de", "Deutsch"), ("en", "English")]
        self.lang_combo.addItems([t for _v, t in self.lang_values])
        self.lang_combo.setCurrentIndex([v_ for v_, _t in self.lang_values].index(self.s.language) if self.s.language in ("auto", "de", "en") else 0)
        self.lang_combo.activated.connect(lambda i: self._language_changed(self.lang_values[i][0]))
        card.box.addWidget(SettingRow(tr("language"), self.lang_combo))
        card.box.addWidget(Divider())
        b = button(tr("open")); b.clicked.connect(self.open_setup)
        card.box.addWidget(SettingRow(tr("setup_wizard").rstrip(" .…"), b, description=tr("setup_desc")))
        card.box.addWidget(Divider())
        b = button(tr("open")); b.clicked.connect(lambda: os.startfile(data_dir()))
        card.box.addWidget(SettingRow(tr("open_log"), b))
        v.addWidget(card)

        about = QHBoxLayout(); about.setContentsMargins(4, 8, 0, 0)
        about.addWidget(caption(tr("about", version=__version__), False)); about.addStretch(1)
        link = button(tr("project_page"), link=True); link.clicked.connect(lambda: webbrowser.open(PROJECT_URL))
        about.addWidget(link); v.addLayout(about)
        v.addStretch(1)
        return w

    def _show_section(self, n):
        changed = self.stack.currentIndex() != n
        self.stack.setCurrentIndex(n); self.nav.set_current(n)
        if changed and self.isVisible() and not T.reduced_motion():
            page = self.stack.widget(n).widget()
            a = QVariantAnimation(self); a.setStartValue(24.0); a.setEndValue(0.0); a.setDuration(220)
            a.setEasingCurve(QEasingCurve.Type.OutCubic)
            a.valueChanged.connect(lambda y: page.move(0, round(y))); a.finished.connect(lambda: page.move(0, 0))
            a.start(QVariantAnimation.DeletionPolicy.DeleteWhenStopped)

    def showEvent(self, e):
        super().showEvent(e); T.dark_caption(self)

    # ================================================================== tray
    def _create_tray(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable(): return
        self.tray = QSystemTrayIcon(QIcon(system.resource("pilotvoice.ico")), self)
        menu = QMenu(); menu.setFont(T.font(14))
        f = T.font(14, QFont.Weight.DemiBold); menu.addAction(tr("tray_show"), self.show_window).setFont(f)
        menu.addSeparator()
        grp = QActionGroup(menu); self.tray_roles = {}
        for role in ("pilot", "atc"):
            a = QAction(tr("role_" + role), menu, checkable=True); a.setChecked(self.s.role == role)
            a.triggered.connect(lambda _c=False, r=role: self.set_role(r)); grp.addAction(a); menu.addAction(a); self.tray_roles[role] = a
        menu.addSeparator()
        self.tray_top = QAction(tr("always_on_top"), menu, checkable=True); self.tray_top.setChecked(self.s.always_on_top)
        self.tray_top.triggered.connect(self.set_on_top); menu.addAction(self.tray_top)
        menu.addSeparator(); menu.addAction(tr("tray_quit"), self.quit)
        self._tray_menu = menu
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda reason: self.show_window() if reason in (QSystemTrayIcon.ActivationReason.Trigger,
                                                                                   QSystemTrayIcon.ActivationReason.DoubleClick) else None)
        self.tray.setToolTip(APP_NAME); self.tray.show()

    # ================================================================== window
    def show_window(self):
        self.showNormal(); self.raise_(); self.activateWindow(); self.setFocus()

    def set_on_top(self, on):
        on = bool(on)
        for w in (self.pin, self.c_top):
            if w.isChecked() != on: w.blockSignals(True); w.setChecked(on); w.blockSignals(False)
        if self.tray: self.tray_top.setChecked(on)
        if on == bool(self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint) and on == self.s.always_on_top: return
        self.s.always_on_top = on; self._save_soon()
        visible = self.isVisible()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, on)
        if visible: self.show(); self.raise_()

    def closeEvent(self, e):
        if self._quitting: e.accept(); return
        if self.s.close_to_tray and self.tray:
            e.ignore(); self.hide()
            if not self._tray_notice_shown:
                self._tray_notice_shown = True; self.tray.showMessage(APP_NAME, tr("tray_hidden"), QIcon(system.resource("pilotvoice.ico")), 4000)
        else:
            e.ignore(); self.quit()

    def quit(self):
        log.info("quit"); self._quitting = True
        self.keys.stop(); self.pipeline.stop(); self._save_now()
        if self.tray: self.tray.hide()
        if self._setup: self._setup.close()
        self.close(); QApplication.quit()

    # ================================================================== audio
    def start_audio(self):
        self._message_key = None
        try:
            warning = self.pipeline.start(self.s.microphone, self.s.output)
            self._set_message(tr(warning[0], **warning[1]) if warning else "", "warn" if warning else "info")
        except AudioError as e:
            key, kw = e.args[0]; self._message_key = key; kw = dict(kw)
            if key == "err_device":
                if str(kw.get("detail", "")).strip(" -") == "": kw["detail"] = tr("err_not_found")
                is_output = bool(self.s.output) and kw.get("name") == self.s.output; self._fault_output = is_output
                text = tr(key, **kw) + " " + tr("err_output_hint" if is_output else "err_device_hint")
            else:
                text = tr(key, **kw)
            self._set_message(text, "error"); log.error("audio start failed: %s", text)
        except Exception as e:
            log.exception("audio start failed"); self._set_message(tr("l_error", detail=e), "error")
        self._update_status()

    def toggle_power(self):
        if self.pipeline.running:
            self.pipeline.stop(); self._set_message("", "info"); self._update_status()
        else:
            self.start_audio()

    def _set_message(self, text, level):
        self._message_level = level
        if level == "error" and self._message_key == "err_no_cable":
            self.info.show_message(text, level, tr("setup_wizard").rstrip(" .…"), self.open_setup)
        elif level == "error" and self._message_key in ("err_device", "err_no_mic"):
            self.info.show_message(text, level, tr("fix_setup"), self._fix_clicked)
        else:
            self.info.show_message(text, level)

    def _fix_clicked(self):
        self.show_window(); self._show_section(2)
        (self.out_combo if self._fault_output else self.mic_combo).setFocus()

    def _update_status(self):
        if not self.pipeline.running:
            err = self._message_level == "error"
            state, dot, sub = ("status_error", "error", tr("sub_error")) if err else ("status_off", "off", tr("sub_off"))
        elif self.engine.transmitting:
            state, dot, sub = "status_on_air", "on_air", tr("sub_on_air")
        else:
            state, dot, sub = "status_ready", "ready", tr("running_hint")
        if self._status != (state, sub):
            self._status = (state, sub)
            self.dot.set_state(dot); self.status_title.setText(tr(state)); self.status_sub.setText(sub)
            if self.tray: self.tray.setToolTip("%s – %s" % (APP_NAME, tr(state)))
        if self.power.isChecked() != self.pipeline.running: self.power.setChecked(self.pipeline.running)

    def _tick(self):
        lvl = self.pipeline.input_level if self.pipeline.running else 0.0
        self.level.set_level(max(0.0, (20 * math.log10(lvl + 1e-9) + 60) / 60) if lvl else 0.0)     # -60 ... 0 dBFS
        self._update_status(); self._update_ptt_label()

    # ================================================================== keys (called from the key thread)
    def _on_ptt(self, down):
        (self.engine.key_down if down else self.engine.key_up)()
        if down: self.post(self._count_ptt)

    def _count_ptt(self):
        self._ptt_count += 1

    def _on_key_event(self, ev):
        self.post(self._handle_key_event, ev)

    def _handle_key_event(self, ev):
        if ev[0] == "new_key":
            self.s.ptt_key = ev[1]; self.s.ptt_key_fixed = self.detector.fixed; self._ptt_count = 0; self._save_soon()
            msg = "ptt_new_taught" if ev[2] == "taught" else "ptt_new_auto"
            self.info.show_message(tr(msg, key=i18n.key_name(ev[1])), "success"); self._message_level = "info"
            QTimer.singleShot(5000, lambda: self.info.hide() if self._message_level == "info" else None)
            log.info("push-to-talk key %s (%s)", ev[1], ev[2])
        elif ev[0] == "teach_failed":
            self._set_message(tr("ptt_learn_failed"), "warn")

    def _on_hotkey(self, digit):
        self.post(self._handle_hotkey, digit)

    def _handle_hotkey(self, d):
        if d == "9": self.set_role("atc")
        elif d == "0": self.set_role("pilot")
        elif self.s.role == "pilot":
            if d == "7": self.set_aircraft("airliner")
            elif d == "8": self.set_aircraft("cessna")
            elif d in "123456": self.set_phase(int(d))

    def teach_key(self):
        self.keys.teach(); self._set_message(tr("ptt_learning"), "info")

    def _update_ptt_label(self):
        if self.detector.teaching: text = tr("ptt_learning")
        elif self.detector.vk:
            text = i18n.key_name(self.detector.vk) + ("  ·  " + tr("ptt_count", n=self._ptt_count) if self._ptt_count else "")
        else: text = tr("ptt_unknown")
        d = self.r_ptt.description
        if d.text() != text: d.setText(text)

    # ================================================================== settings changes
    def _log_config(self):
        log.info("config: %s %s %d", self.s.role, self.s.aircraft, self.s.phase)

    def set_role(self, role):
        if role == self.s.role: return
        self.s.role = role; self.f_role.set_value(role); self.pipeline.call(setattr, self.engine, "role", role)
        if self.tray: self.tray_roles[role].setChecked(True)
        self._update_role_widgets(); self._log_config(); self._save_soon()

    def _update_role_widgets(self):
        pilot = self.s.role == "pilot"
        for k in list(self.f_aircraft.keys.values()) + list(self.f_phase.keys.values()): k.setEnabled(pilot)
        for l in (self.r_aircraft.title, self.l_phase):
            l.setStyleSheet("color: %s; background: transparent;" % (T.TEXT if pilot else T.TEXT_DISABLED).name())
        self.atc_note.setVisible(not pilot)
        self.hk_note.setVisible(not self.s.hotkeys)

    def set_aircraft(self, aircraft):
        if aircraft == self.s.aircraft: return
        self.s.aircraft = aircraft; self.f_aircraft.set_value(aircraft)
        self.pipeline.call(setattr, self.engine, "aircraft", aircraft); self._log_config(); self._save_soon()

    def set_phase(self, phase):
        if phase == self.s.phase: return
        self.s.phase = int(phase); self.f_phase.set_value(self.s.phase)
        self.pipeline.call(setattr, self.engine, "phase", self.s.phase); self._log_config(); self._save_soon()

    def _set_engine(self, name, value):
        setattr(self.s, name, float(value)); self.pipeline.call(setattr, self.engine, name, float(value)); self._save_soon()

    def _set_tone(self, role, value):
        value = round(float(value) * 2) / 2
        setattr(self.s, "atc_tone" if role == "atc" else "pilot_tone", value)
        self.pipeline.call(self.engine.set_tone, role, value); self._save_soon()

    def _set_atc_noise(self, value):
        self.s.atc_noise_db = float(value); self.pipeline.call(self.engine.set_atc_noise, self.s.atc_noise_db); self._save_soon()

    def _set_squelch(self, value):
        self.s.squelch_volume = float(value); self.pipeline.call(self.engine.set_squelch_volume, self.s.squelch_volume); self._save_soon()

    def _reset_sound(self):
        for name, sl in self.scales.items():
            setattr(self.s, name, getattr(SOUND_DEFAULTS, name))
            sl.blockSignals(True); sl.set_real(getattr(SOUND_DEFAULTS, name)); sl.blockSignals(False); sl.refresh()
        self.pipeline.call(self.s.apply_to, self.engine); self._save_soon()

    def _fill_devices(self):
        try:
            self._mics = list_devices("in"); self._outs = list_devices("out")
        except Exception:
            log.exception("listing devices failed"); self._mics, self._outs = [], []
        default = tr("windows_default")
        for combo, names, setting in ((self.mic_combo, self._mics, self.s.microphone), (self.out_combo, self._outs, self.s.output)):
            combo.blockSignals(True); combo.clear(); combo.addItems([default] + names)
            current = default if not setting else next((n for n in names if setting.lower() in n.lower()), setting)
            if combo.findText(current) < 0: combo.addItem(current)
            combo.setCurrentText(current); combo.setToolTip(current); combo.blockSignals(False)

    def _device_changed(self):
        default = tr("windows_default")
        mic, out = self.mic_combo.currentText(), self.out_combo.currentText()
        self.s.microphone = "" if mic == default else mic
        self.s.output = "" if out == default else out
        for c in (self.mic_combo, self.out_combo): c.setToolTip(c.currentText())
        self._save_now(); self.pipeline.stop(); self.start_audio()

    def _autostart_changed(self, on):
        try: system.set_autostart(on)
        except OSError as e:
            log.exception("autostart"); self._set_message(tr("l_error", detail=e), "error")
            self.c_autostart.blockSignals(True); self.c_autostart.setChecked(system.autostart_enabled()); self.c_autostart.blockSignals(False)

    def _options_changed(self, _on=None):
        self.s.start_minimized = self.c_minimized.isChecked(); self.s.close_to_tray = self.c_tray.isChecked()
        self.s.hotkeys = self.c_hotkeys.isChecked(); self.keys.hotkeys_enabled = self.s.hotkeys
        self.hk_note.setVisible(not self.s.hotkeys); self._save_soon()

    def _language_changed(self, value):
        self.s.language = value; self._save_now(); self._set_message(tr("lang_restart"), "info")

    def _save_soon(self):
        self._save_timer.start()

    def _save_now(self):
        self._save_timer.stop(); self.s.save()

    # ================================================================== voice test, setup
    def start_voice_test(self, status=None, button_=None):
        status = status or self.test_status; btn = button_ or self.b_test
        btn.setEnabled(False)

        def progress(state, left):
            self.post(status.setText, tr("test_recording", s=left) if state == "recording" else tr("test_playing"))

        def done(err):
            self.post(status.setText, tr(err[0], **err[1]) if err else tr("test_done"))
            self.post(btn.setEnabled, True)
        status.setText(tr("test_get_ready"))
        voice_test(self.s, self.s.microphone, 5, progress, done)

    def open_setup(self):
        from .setup_window import SetupWindow
        if self._setup and self._setup.isVisible():
            self._setup.raise_(); self._setup.activateWindow(); return
        self.show_window()
        self._setup = SetupWindow(self, on_close=lambda: (self._fill_devices(), self.pipeline.stop(), self.start_audio()))
        self._setup.show()
