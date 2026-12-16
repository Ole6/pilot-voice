"""Program start: command line, logging, single instance, Qt application."""
import argparse
import logging
import logging.handlers
import os
import sys

from . import APP_NAME, __version__, i18n, system
from .settings import Settings, data_dir

log = logging.getLogger("pilotvoice")


def _setup_logging():
    handler = logging.handlers.RotatingFileHandler(os.path.join(data_dir(), "pilotvoice.log"), maxBytes=512_000,
                                                   backupCount=1, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger(); root.setLevel(logging.INFO); root.addHandler(handler)
    if sys.stderr and not system.FROZEN: root.addHandler(logging.StreamHandler())


def main(argv=None):
    parser = argparse.ArgumentParser(prog="pilotvoice", description="Aviation radio voice for Discord.")
    parser.add_argument("--minimized", action="store_true", help="start in the tray (used by autostart)")
    parser.add_argument("--setup", action="store_true", help="open the setup assistant")
    parser.add_argument("--version", action="version", version="%s %s" % (APP_NAME, __version__))
    args = parser.parse_args(argv)

    _setup_logging()
    settings = Settings.load()
    i18n.set_language(settings.language)
    log.info("%s %s starting", APP_NAME, __version__)
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PilotVoice.App")
    except Exception:
        pass

    instance = system.SingleInstance()
    if not instance.first:
        instance.signal_first(); return 0

    from PySide6.QtWidgets import QApplication, QMessageBox
    from .ui import theme
    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME); app.setQuitOnLastWindowClosed(False)
    theme.load_fonts(); app.setFont(theme.font(14)); app.setStyleSheet(theme.stylesheet())
    theme.install_focus_tracker(app)
    from PySide6.QtCore import Qt
    for effect in (Qt.UIEffect.UI_AnimateCombo, Qt.UIEffect.UI_AnimateMenu, Qt.UIEffect.UI_FadeMenu,
                   Qt.UIEffect.UI_AnimateTooltip, Qt.UIEffect.UI_FadeTooltip):
        app.setEffectEnabled(effect, not theme.reduced_motion())
    try:
        from .ui.main_window import MainWindow
        window = MainWindow(settings, minimized=args.minimized or settings.start_minimized, open_setup=args.setup)
    except Exception as e:
        log.exception("start failed")
        QMessageBox.critical(None, APP_NAME, str(e)); return 1
    instance.listen(lambda: window.post(window.show_window))
    return app.exec()
