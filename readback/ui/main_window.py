"""Main window: a printer housing with three keys (Radio / Sound / Setup) printing on a paper strip."""
import logging
import math
import os
import time
import webbrowser

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QActionGroup, QFont, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (QComboBox, QGridLayout, QHBoxLayout, QLabel, QMenu, QSizePolicy, QStackedWidget, QSystemTrayIcon,
                               QVBoxLayout, QWidget)

from .. import APP_NAME, PROJECT_URL, __version__, i18n, system
from ..audio import AudioError, AudioPipeline, list_devices, voice_test
from ..engine import RadioEngine
from ..i18n import tr
from ..keyboard import KeyWatcher, PushToTalkDetector
from ..settings import Settings, data_dir
from . import theme as T
from .widgets import (CheckField, Errata, FieldGrid, FieldGroup, FieldKey, Housing, HousingKey, Lamp, LevelMeter,
                      PaperSlot, PaperStrip, PrintedScale, PrintLog, Rule, key_row, label)

log = logging.getLogger("readback")
SOUND_DEFAULTS = Settings()
LABEL_W = 92


def zulu():
    return time.strftime("%H%MZ", time.gmtime())


class Bridge(QObject):
    """runs callables on the UI thread when posted from audio, key or instance threads"""
    call = Signal(object, tuple)

    def __init__(self):
        super().__init__(); self.call.connect(lambda fn, args: fn(*args), Qt.ConnectionType.QueuedConnection)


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
        self._setup = None; self._tray_notice_shown = False; self._quitting = False
        self._save_timer = QTimer(self, singleShot=True, interval=600); self._save_timer.timeout.connect(self._save_now)

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(system.resource("readback.ico")))
        self.setFixedWidth(500)
        self._build()
        self._create_tray()

        self.keys.start()
        self.start_audio()
        self._log_config()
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
        root = QVBoxLayout(self); root.setContentsMargins(0, 0, 0, 0); root.setSpacing(0)

        # --- printer housing: lamp, status, wordmark, power; section keys
        head = Housing(); hl = QVBoxLayout(head); hl.setContentsMargins(18, 14, 18, 12); hl.setSpacing(12)
        top = QHBoxLayout(); top.setSpacing(10)
        self.lamp = Lamp(); top.addWidget(self.lamp)
        self.status_word = QLabel(); self.status_word.setFont(T.font(13, QFont.Weight.Bold, 2.0))
        self.status_word.setStyleSheet("color: %s;" % T.ON_HOUSING.name()); top.addWidget(self.status_word)
        top.addStretch(1)
        mark = QLabel("READBACK"); mark.setFont(T.font(11, QFont.Weight.Medium, 4.0))
        mark.setStyleSheet("color: %s;" % T.ON_HOUSING_SOFT.name()); top.addWidget(mark); top.addSpacing(14)
        self.b_power = HousingKey(tr("power_off"), accent=True); self.b_power.clicked.connect(self.toggle_power)
        self.b_power.setMinimumWidth(118); top.addWidget(self.b_power)
        hl.addLayout(top)
        keys = QHBoxLayout(); keys.setSpacing(6)
        self.section_keys = []
        for i, key in enumerate(("tab_radio", "tab_sound", "tab_settings")):
            k = HousingKey(tr(key), checkable=True); k.setAutoExclusive(True); k.setToolTip("Ctrl+%d" % (i + 1))
            sc = QShortcut(QKeySequence("Ctrl+%d" % (i + 1)), self); sc.activated.connect(lambda n=i: self._show_section(n))
            k.clicked.connect(lambda _c=False, n=i: self._show_section(n)); keys.addWidget(k); self.section_keys.append(k)
        hl.addLayout(keys)
        root.addWidget(head); root.addWidget(PaperSlot())

        # --- the paper
        self.paper = PaperStrip(); pl = QVBoxLayout(self.paper); pl.setSpacing(0)
        self.header = Rule(tr("tab_radio"), zulu()); pl.addWidget(self.header); pl.addSpacing(14)
        self.stack = QStackedWidget(); self.stack.setStyleSheet("background: transparent;")
        self.stack.addWidget(self._radio()); self.stack.addWidget(self._sound()); self.stack.addWidget(self._settings())
        pl.addWidget(self.stack, 1)
        pl.addSpacing(10); pl.addWidget(Rule(dashed=True)); pl.addSpacing(8)
        foot = QHBoxLayout(); foot.setSpacing(12)
        self.errata = Errata(); foot.addWidget(self.errata, 1)
        self.b_fix = FieldKey(tr("fix_setup"), checkable=False); self.b_fix.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.b_fix.setFixedWidth(self.b_fix.sizeHint().width() + 8); self.b_fix.hide()
        self.b_fix.clicked.connect(self._fix_clicked); foot.addWidget(self.b_fix, 0, Qt.AlignmentFlag.AlignTop)
        pl.addLayout(foot); pl.addSpacing(4)
        self.printlog = PrintLog(3); pl.addWidget(self.printlog)
        root.addWidget(self.paper, 1)
        self._show_section(0); self._update_role_widgets()

    def _row(self, grid, r, text, widget, top_pad=0):
        l = label(text, 11, soft=True, weight=QFont.Weight.Medium, spacing=1.0)
        l.setFixedWidth(LABEL_W); l.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        grid.addWidget(l, r, 0, Qt.AlignmentFlag.AlignTop if top_pad else Qt.AlignmentFlag.AlignVCenter)
        if isinstance(widget, QWidget): grid.addWidget(widget, r, 1)
        else: grid.addLayout(widget, r, 1)

    def _page(self):
        w = QWidget(); g = QGridLayout(w); g.setContentsMargins(0, 0, 0, 0)
        g.setHorizontalSpacing(10); g.setVerticalSpacing(12); g.setColumnStretch(1, 1)
        return w, g

    def _radio(self):
        w, g = self._page(); s = self.s
        self.f_role = FieldGroup([("pilot", tr("role_pilot")), ("atc", tr("role_atc"))])
        self.f_role.set_value(s.role); self.f_role.changed.connect(self.set_role)
        self._row(g, 0, tr("role"), self.f_role)
        self.f_aircraft = FieldGroup([("airliner", tr("airliner")), ("cessna", tr("cessna"))])
        self.f_aircraft.set_value(s.aircraft); self.f_aircraft.changed.connect(self.set_aircraft)
        self._row(g, 1, tr("aircraft"), self.f_aircraft)
        phases = FieldGrid([(p, tr("phase_%d" % p)) for p in range(1, 7)], columns=3)
        phases.changed.connect(self.set_phase)
        self.phase_keys = phases.keys; self.phase_keys[s.phase].setChecked(True)
        self._row(g, 2, tr("phase"), phases)
        self.atc_note = label(tr("atc_hint"), 12, soft=True, caps=False, wrap=True, spacing=0.2)
        g.addWidget(self.atc_note, 3, 1)

        ptt = QHBoxLayout(); ptt.setSpacing(10)
        self.ptt_label = label("", 12, weight=QFont.Weight.Medium, spacing=0.6); ptt.addWidget(self.ptt_label, 1)
        teach = FieldKey(tr("ptt_learn"), checkable=False); teach.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        teach.setFixedWidth(teach.sizeHint().width() + 8); teach.clicked.connect(self.teach_key); ptt.addWidget(teach)
        self._row(g, 4, tr("ptt"), ptt)
        self.level = LevelMeter(); self.level.setAccessibleName(tr("input_level")); self._row(g, 5, tr("input_level"), self.level)
        g.setRowMinimumHeight(6, 6)
        g.addWidget(Rule(tr("in_game")), 7, 0, 1, 2)
        keys = QGridLayout(); keys.setHorizontalSpacing(16); keys.setVerticalSpacing(6); keys.setContentsMargins(0, 4, 0, 0)
        combo = tr("hk_combo")
        for i, (digits, what) in enumerate((("0", tr("role_pilot")), ("9", tr("role_atc")), ("1–6", tr("phase")),
                                            ("7 / 8", "%s / %s" % (tr("airliner"), tr("cessna"))))):
            keys.addWidget(label("%s + %s" % (combo, digits), 12, weight=QFont.Weight.Medium, spacing=0.6), i, 0)
            keys.addWidget(label(what, 12, soft=True, spacing=0.6), i, 1)
        keys.setColumnStretch(1, 1)
        g.addLayout(keys, 8, 0, 1, 2)
        g.setRowStretch(9, 1)
        return w

    def _scale_row(self, g, r, key, lo, hi, value, on_change, left, right, fmt):
        box = QVBoxLayout(); box.setSpacing(0); box.setContentsMargins(0, 0, 0, 2)
        head = QHBoxLayout(); head.setContentsMargins(0, 0, 0, 0)
        head.addWidget(label(tr(key), 12, weight=QFont.Weight.Medium, spacing=1.0)); head.addStretch(1)
        readout = label("", 12, weight=QFont.Weight.DemiBold, spacing=0.6, caps=False); head.addWidget(readout)
        box.addLayout(head)
        sc = PrintedScale(lo, hi, value); sc.setAccessibleName(tr(key)); box.addWidget(sc)
        ends = QHBoxLayout(); ends.setContentsMargins(0, 0, 0, 0)
        ends.addWidget(label(left, 10, soft=True, spacing=1.0)); ends.addStretch(1); ends.addWidget(label(right, 10, soft=True, spacing=1.0))
        box.addLayout(ends)

        def changed(_v=None):
            readout.setText(fmt(sc.real()))
            if _v is not None: on_change(sc.real())
        sc.valueChanged.connect(changed); changed()
        sc.refresh = changed
        g.addLayout(box, r, 0, 1, 2)
        return sc

    def _sound(self):
        w, g = self._page(); s = self.s; g.setVerticalSpacing(6)
        tone = lambda v: "%+.1f" % (round(v * 2) / 2) if abs(v) >= 0.25 else "0.0"
        db = lambda v: "%d dB" % round(v)
        pct = lambda v: "%d %%" % round(v * 100)
        self.scales = {
            "pilot_tone": self._scale_row(g, 0, "tone_pilot", -4, 4, s.pilot_tone, lambda v: self._set_tone("pilot", v), tr("darker"), tr("brighter"), tone),
            "atc_tone": self._scale_row(g, 1, "tone_atc", -4, 4, s.atc_tone, lambda v: self._set_tone("atc", v), tr("darker"), tr("brighter"), tone),
            "atc_noise_db": self._scale_row(g, 2, "atc_noise", -50, -24, s.atc_noise_db, self._set_atc_noise, tr("quiet"), tr("loud"), db),
            "squelch_volume": self._scale_row(g, 3, "squelch", 0, 2, s.squelch_volume, self._set_squelch, tr("quiet"), tr("loud"), pct),
            "cockpit_noise": self._scale_row(g, 4, "cockpit", 0, 1, s.cockpit_noise, lambda v: self._set_engine("cockpit_noise", v), tr("quiet"), tr("loud"), pct),
            "radio_noise": self._scale_row(g, 5, "radio_noise", 0, 1, s.radio_noise, lambda v: self._set_engine("radio_noise", v), tr("quiet"), tr("loud"), pct),
            "volume": self._scale_row(g, 6, "volume", 0.2, 1.5, s.volume, lambda v: self._set_engine("volume", v), tr("quiet"), tr("loud"), pct),
        }
        self.b_test = FieldKey(tr("voice_test").rstrip(" .…"), checkable=False); self.b_test.clicked.connect(self.start_voice_test)
        reset = FieldKey(tr("reset_sound"), checkable=False); reset.clicked.connect(self._reset_sound)
        g.addLayout(key_row(self.b_test, reset), 7, 0, 1, 2)
        self.test_status = label("", 12, caps=False, spacing=0.2); g.addWidget(self.test_status, 8, 0, 1, 2)
        g.setRowStretch(9, 1)
        return w

    def _settings(self):
        w, g = self._page(); g.setVerticalSpacing(10)
        self.mic_combo = QComboBox(); self.out_combo = QComboBox()
        for c in (self.mic_combo, self.out_combo):
            c.setCursor(Qt.CursorShape.PointingHandCursor); c.activated.connect(lambda _i: self._device_changed())
        self._row(g, 0, tr("microphone"), self.mic_combo); self._row(g, 1, tr("output").replace(" an Discord", "").replace(" to Discord", ""), self.out_combo)
        g.addWidget(label(tr("device_hint"), 12, soft=True, caps=False, wrap=True, spacing=0.2), 2, 1)
        self._fill_devices()

        checks = QVBoxLayout(); checks.setSpacing(4)
        self.c_autostart = CheckField(tr("autostart")); self.c_autostart.setChecked(system.autostart_enabled())
        self.c_minimized = CheckField(tr("start_minimized")); self.c_minimized.setChecked(self.s.start_minimized)
        self.c_tray = CheckField(tr("close_to_tray")); self.c_tray.setChecked(self.s.close_to_tray)
        self.c_hotkeys = CheckField(tr("hotkeys")); self.c_hotkeys.setChecked(self.s.hotkeys)
        self.c_autostart.toggled.connect(self._autostart_changed)
        for c in (self.c_autostart, self.c_minimized, self.c_tray, self.c_hotkeys):
            if c is not self.c_autostart: c.toggled.connect(self._options_changed)
            checks.addWidget(c)
        self._row(g, 3, tr("startup"), checks, top_pad=True)

        self.lang_values = [("auto", tr("lang_auto")), ("de", "Deutsch"), ("en", "English")]
        self.f_lang = FieldGroup(self.lang_values); self.f_lang.set_value(self.s.language); self.f_lang.changed.connect(self._language_changed)
        self._row(g, 4, tr("language"), self.f_lang)

        b1 = FieldKey(tr("setup_wizard").rstrip(" .…"), checkable=False); b1.clicked.connect(self.open_setup)
        b2 = FieldKey(tr("open_log"), checkable=False); b2.clicked.connect(lambda: os.startfile(data_dir()))
        g.addLayout(key_row(b1, b2), 5, 0, 1, 2)
        about = QHBoxLayout()
        about.addWidget(label(tr("about", version=__version__), 10, soft=True, spacing=0.6))
        about.addStretch(1)
        link = label(tr("project_page"), 10, weight=QFont.Weight.DemiBold, spacing=0.6)
        link.setCursor(Qt.CursorShape.PointingHandCursor); link.mousePressEvent = lambda e: webbrowser.open(PROJECT_URL)
        about.addWidget(link)
        g.addLayout(about, 6, 0, 1, 2)
        g.setRowStretch(7, 1)
        return w

    def _show_section(self, n):
        changed = self.stack.currentIndex() != n
        self.stack.setCurrentIndex(n); self.section_keys[n].setChecked(True)
        self.header.set_text(tr(("tab_radio", "tab_sound", "tab_settings")[n]), zulu())
        if changed and self.isVisible() and not T.reduced_motion(): self._feed(self.stack.widget(n))

    def _feed(self, page):
        """the new section comes out of the printer slot"""
        from PySide6.QtCore import QEasingCurve, QVariantAnimation
        anim = QVariantAnimation(self); anim.setStartValue(-36.0); anim.setEndValue(0.0)
        anim.setDuration(200); anim.setEasingCurve(QEasingCurve.Type.OutExpo)
        anim.valueChanged.connect(lambda y: page.move(0, round(y)))
        anim.finished.connect(lambda: page.move(0, 0)); anim.start(QVariantAnimation.DeletionPolicy.DeleteWhenStopped)

    def showEvent(self, e):
        super().showEvent(e); T.dark_caption(self)

    # ================================================================== tray
    def _create_tray(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable(): return
        self.tray = QSystemTrayIcon(QIcon(system.resource("readback.ico")), self)
        menu = QMenu()
        menu.addAction(tr("tray_show"), self.show_window).setFont(T.font(12, QFont.Weight.DemiBold, 0.4, caps=False))
        menu.addSeparator()
        grp = QActionGroup(menu); self.tray_roles = {}
        for role in ("pilot", "atc"):
            a = QAction(tr("role_" + role), menu, checkable=True); a.setChecked(self.s.role == role)
            a.triggered.connect(lambda _c=False, r=role: self.set_role(r)); grp.addAction(a); menu.addAction(a); self.tray_roles[role] = a
        menu.addSeparator(); menu.addAction(tr("tray_quit"), self.quit)
        self._tray_menu = menu
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda reason: self.show_window() if reason in (QSystemTrayIcon.ActivationReason.Trigger,
                                                                                   QSystemTrayIcon.ActivationReason.DoubleClick) else None)
        self.tray.setToolTip(APP_NAME); self.tray.show()

    # ================================================================== window
    def show_window(self):
        self.showNormal(); self.raise_(); self.activateWindow(); self.setFocus()

    def closeEvent(self, e):
        if self._quitting: e.accept(); return
        if self.s.close_to_tray and self.tray:
            e.ignore(); self.hide()
            if not self._tray_notice_shown:
                self._tray_notice_shown = True; self.tray.showMessage(APP_NAME, tr("tray_hidden"), QIcon(system.resource("readback.ico")), 4000)
        else:
            e.ignore(); self.quit()

    def quit(self):
        log.info("quit"); self._quitting = True
        self.keys.stop(); self.pipeline.stop(); self._save_now()
        if self.tray: self.tray.hide()
        from PySide6.QtWidgets import QApplication
        self.close(); QApplication.quit()

    # ================================================================== audio
    def start_audio(self):
        self._message_key = None
        try:
            warning = self.pipeline.start(self.s.microphone, self.s.output)
            self._set_message(tr(warning[0], **warning[1]) if warning else tr("running_hint"), "warn" if warning else "info")
            self.printlog.print_line("%s  %s" % (zulu(), tr("log_on")))
        except AudioError as e:
            key, kw = e.args[0]; self._message_key = key; kw = dict(kw)
            if key == "err_device":
                if str(kw.get("detail", "")).strip(" -") == "": kw["detail"] = tr("err_not_found")
                is_output = bool(self.s.output) and kw.get("name") == self.s.output; self._fault_output = is_output
                text = tr(key, **kw) + "  " + tr("err_output_hint" if is_output else "err_device_hint")
            else:
                text = tr(key, **kw)
            self._set_message(text, "error"); log.error("audio start failed: %s", text)
        except Exception as e:
            log.exception("audio start failed"); self._set_message(tr("l_error", detail=e), "error")
        self._update_status()

    def toggle_power(self):
        if self.pipeline.running:
            self.pipeline.stop(); self._set_message("", "info"); self.printlog.print_line("%s  %s" % (zulu(), tr("log_off")))
            self._update_status()
        else:
            self.start_audio()

    def _set_message(self, text, level):
        self._message_level = level; self.errata.set_message(text, level)
        fixable = level == "error" and self._message_key in ("err_device", "err_no_cable", "err_no_mic")
        self.b_fix.setVisible(fixable)

    def _fix_clicked(self):
        if self._message_key == "err_no_cable": self.open_setup()
        else:
            self.show_window(); self._show_section(2)
            (self.out_combo if self._fault_output else self.mic_combo).setFocus()

    def _update_status(self):
        if not self.pipeline.running:
            state = "status_error" if self._message_level == "error" else "status_off"
            lamp = "error" if state == "status_error" else "off"
        elif self.engine.transmitting:
            state, lamp = "status_on_air", "on_air"
        else:
            state, lamp = "status_ready", "ready"
        self.lamp.set_state(lamp)
        text = tr(state)
        if self.status_word.text() != text:
            self.status_word.setText(text)
            col = {"on_air": T.AMBER, "error": T.ERRATA_ON_HOUSING}.get(lamp, T.ON_HOUSING)
            self.status_word.setStyleSheet("color: %s;" % col.name())
        self.b_power.setText(tr("power_off") if self.pipeline.running else tr("power_on"))
        if self.tray: self.tray.setToolTip("%s – %s" % (APP_NAME, text))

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
            self.printlog.print_line("%s  %s" % (zulu(), tr(msg, key=i18n.key_name(ev[1])).upper()))
            self._set_message(tr("running_hint") if self.pipeline.running else "", "info")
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
        self.keys.teach(); self._set_message(tr("ptt_learning"), "warn")

    def _update_ptt_label(self):
        if self.detector.teaching: text = tr("ptt_learning")
        elif self.detector.vk:
            text = i18n.key_name(self.detector.vk) + ("  ·  %dx" % self._ptt_count if self._ptt_count else "")
        else: text = tr("ptt_unknown")
        caps = not self.detector.teaching and bool(self.detector.vk)
        f = self.ptt_label.font(); f.setCapitalization(QFont.Capitalization.AllUppercase if caps else QFont.Capitalization.MixedCase)
        if f != self.ptt_label.font(): self.ptt_label.setFont(f)
        self.ptt_label.setWordWrap(not caps)
        if self.ptt_label.text() != text: self.ptt_label.setText(text)

    # ================================================================== settings changes
    def _log_config(self):
        if self.s.role == "atc": text = tr("role_atc")
        else: text = "%s  %s  %d %s" % (tr("role_pilot"), tr(self.s.aircraft), self.s.phase, tr("phase_%d" % self.s.phase))
        self.printlog.print_line(("%s  %s" % (zulu(), text)).upper())

    def set_role(self, role):
        if role == self.s.role: return
        self.s.role = role; self.f_role.set_value(role); self.pipeline.call(setattr, self.engine, "role", role)
        if self.tray: self.tray_roles[role].setChecked(True)
        self._update_role_widgets(); self._log_config(); self._save_soon()

    def _update_role_widgets(self):
        pilot = self.s.role == "pilot"
        for k in list(self.f_aircraft.keys.values()) + list(self.phase_keys.values()): k.setEnabled(pilot)
        self.atc_note.setVisible(not pilot)

    def set_aircraft(self, aircraft):
        if aircraft == self.s.aircraft: return
        self.s.aircraft = aircraft; self.f_aircraft.set_value(aircraft)
        self.pipeline.call(setattr, self.engine, "aircraft", aircraft); self._log_config(); self._save_soon()

    def set_phase(self, phase):
        if phase == self.s.phase: return
        self.s.phase = int(phase); self.phase_keys[phase].setChecked(True)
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
        for name, sc in self.scales.items():
            setattr(self.s, name, getattr(SOUND_DEFAULTS, name)); sc.set_real(getattr(SOUND_DEFAULTS, name)); sc.refresh()
        self.pipeline.call(self.s.apply_to, self.engine); self._save_soon()
        self.printlog.print_line("%s  %s" % (zulu(), tr("reset_sound").upper()))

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
            combo.setCurrentText(current); combo.blockSignals(False)

    def _device_changed(self):
        default = tr("windows_default")
        mic, out = self.mic_combo.currentText(), self.out_combo.currentText()
        self.s.microphone = "" if mic == default else mic
        self.s.output = "" if out == default else out
        self._save_now(); self.pipeline.stop(); self.start_audio()

    def _autostart_changed(self, on):
        try: system.set_autostart(on)
        except OSError as e:
            log.exception("autostart"); self._set_message(tr("l_error", detail=e), "error")
            self.c_autostart.blockSignals(True); self.c_autostart.setChecked(system.autostart_enabled()); self.c_autostart.blockSignals(False)

    def _options_changed(self, _on=None):
        self.s.start_minimized = self.c_minimized.isChecked(); self.s.close_to_tray = self.c_tray.isChecked()
        self.s.hotkeys = self.c_hotkeys.isChecked(); self.keys.hotkeys_enabled = self.s.hotkeys; self._save_soon()

    def _language_changed(self, value):
        self.s.language = value; self._save_now(); self._set_message(tr("lang_restart"), "warn")

    def _save_soon(self):
        self._save_timer.start()

    def _save_now(self):
        self._save_timer.stop(); self.s.save()

    # ================================================================== voice test, setup
    def start_voice_test(self):
        self.b_test.setEnabled(False)

        def progress(state, left):
            self.post(self.test_status.setText, tr("test_recording", s=left) if state == "recording" else tr("test_playing"))

        def done(err):
            self.post(self.test_status.setText, tr(err[0], **err[1]) if err else tr("test_done"))
            self.post(self.b_test.setEnabled, True)
        self.test_status.setText(tr("test_intro"))
        self.test_status.setWordWrap(True)
        voice_test(self.s, self.s.microphone, 5, progress, done)

    def open_setup(self):
        from .setup_window import SetupWindow
        if self._setup and self._setup.isVisible():
            self._setup.raise_(); self._setup.activateWindow(); return
        self.show_window()
        self._setup = SetupWindow(on_close=lambda: (self._fill_devices(), self.pipeline.stop(), self.start_audio()))
        self._setup.show()
