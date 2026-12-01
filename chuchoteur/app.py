"""Application Chuchoteur : icône de notification, raccourci global, lecture."""
from __future__ import annotations

import ctypes
import logging
import os
import queue
import sys
import threading
from datetime import datetime
from pathlib import Path

import pystray
from PIL import Image, ImageDraw

from . import config
from . import __version__
from .audio import Player
from .engine import Engine
from .hotkey import Hotkey
from .normalize_fr import normalize_report
from .selection import get_selected_text
from .tts import stream_pcm

log = logging.getLogger("chuchoteur")
_MUTEX = None


def _setup_logging() -> None:
    path = config.DATA_DIR / "logs" / "chuchoteur.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    handlers: list[logging.Handler] = [logging.FileHandler(path, encoding="utf-8")]
    if sys.stderr is not None and sys.stderr.isatty():
        handlers.append(logging.StreamHandler())
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=handlers,
    )


def _single_instance() -> bool:
    global _MUTEX
    _MUTEX = ctypes.windll.kernel32.CreateMutexW(None, False, "Chuchoteur_SingleInstance_v1")
    return ctypes.windll.kernel32.GetLastError() != 183  # ERROR_ALREADY_EXISTS


def _icon_image() -> Image.Image:
    path = config.APP_DIR / "Assets" / "chuchoteur-256.png"
    try:
        return Image.open(path).convert("RGBA")
    except Exception:
        pass
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((2, 2, 62, 62), radius=16, fill=(237, 114, 3, 255))
    draw.polygon([(15, 27), (25, 27), (34, 17), (34, 47), (25, 37), (15, 37)], fill="white")
    draw.arc((34, 18, 57, 46), start=-70, end=70, fill="white", width=4)
    return img


def _make_pystray_tolerant() -> None:
    """Certains contextes refusent ChangeWindowMessageFilterEx ; l'icône reste
    utilisable sans ce filtre, donc on neutralise l'échec au lieu de planter."""
    try:
        from pystray._util import win32 as pw
        original = pw.ChangeWindowMessageFilterEx
    except Exception:
        return

    def safe(*args, **kwargs):
        try:
            return original(*args, **kwargs)
        except Exception:
            return False

    pw.ChangeWindowMessageFilterEx = safe


class ChuchoteurApp:
    def __init__(self, settings: dict):
        self.settings = settings
        self.engine = Engine(
            settings["port"],
            settings["model_config"],
            settings["voice"],
            config.DATA_DIR / "logs" / "pocket-tts.log",
            quantize=settings.get("quantize", True),
        )
        self.player = Player(buffer_ms=settings["buffer_ms"])
        self.icon: pystray.Icon | None = None
        self.ui = None
        self.ui_queue: queue.Queue = queue.Queue()
        self._capturing = threading.Lock()
        # Toggle de session : non persistant, pour ne pas laisser une supposition
        # active d'un eleve a l'autre sur un poste partage.
        self.science_mode = bool(settings.get("science_mode", False))

    # -- actions ---------------------------------------------------------
    def read(self) -> None:
        if self.player.is_playing:
            self.player.stop()
            return
        if not self._capturing.acquire(blocking=False):
            return
        try:
            text = get_selected_text(use_uia=self.settings.get("use_uia", False))
        finally:
            self._capturing.release()
        if not text:
            log.info("Aucun texte selectionne")
            self._emit({"kind": "vide", "message": "Aucun texte sélectionné.",
                        "time": datetime.now().strftime("%H:%M:%S")})
            self._notify("Aucun texte sélectionné.")
            return
        self.speak(text)

    def speak(self, text: str) -> None:
        original = " ".join(text.split())
        if not original:
            return
        unknown = sorted({
            f"U+{ord(ch):04X}" for ch in original
            if ord(ch) > 127 and not ch.isalpha() and not ch.isspace()
            and ch not in "²³¹⁰⁴⁵⁶⁷⁸⁹√×÷=≠≤≥≈±^°€…’‘“”«»–—₀₁₂₃₄₅₆₇₈₉ₙ"
        })
        if unknown:
            log.info("Caracteres non standard dans la selection : %s", ", ".join(unknown))
        text, refusals = normalize_report(
            original, assume_square=self.science_mode
        )
        if self.settings.get("log_text"):
            log.info("Texte normalise : %s", text[:300])
        for snippet, reason in refusals[:5]:
            log.info("Formule non prise en charge (%s) : %s", reason, snippet[:160])
        if refusals:
            self._log_refusals(refusals)
        self._emit({
            "kind": "lecture",
            "raw": original,
            "normalized": text,
            "refusals": refusals,
            "time": datetime.now().strftime("%H:%M:%S"),
        })
        log.info("Lecture de %d caracteres", len(text))
        try:
            self.player.play(stream_pcm(text, port=self.settings["port"]))
        except Exception as exc:
            log.exception("Synthese impossible")
            self._notify(f"Erreur : {exc}")

    def test_voice(self) -> None:
        self.speak(
            "Bonjour ! Je suis le Chuchoteur. Je lis le texte que tu sélectionnes, "
            "avec une voix douce et naturelle."
        )

    def quit(self) -> None:
        self.player.stop()
        self.engine.stop()
        if self.icon is not None:
            self.icon.stop()
        self._emit({"kind": "quit"})

    def _emit(self, event: dict) -> None:
        try:
            self.ui_queue.put_nowait(event)
        except Exception:
            pass

    def open_logs(self) -> None:
        os.startfile(config.DATA_DIR / "logs")

    def _notify(self, message: str) -> None:
        try:
            if self.icon is not None:
                self.icon.notify(message, "Chuchoteur")
        except Exception:
            pass

    def _log_refusals(self, refusals: list[tuple[str, str]]) -> None:
        path = config.DATA_DIR / "logs" / "formules_refusees.log"
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with open(path, "a", encoding="utf-8") as fh:
                for snippet, reason in refusals:
                    fh.write(f"{stamp}\t{reason}\t{snippet[:300]}\n")
        except Exception:
            log.exception("Journal des formules refusees inaccessible")

    def open_refusals(self) -> None:
        path = config.DATA_DIR / "logs" / "formules_refusees.log"
        if path.exists():
            os.startfile(path)
        else:
            self._notify("Aucune formule refusée pour l'instant.")

    def toggle_science(self) -> None:
        self.science_mode = not self.science_mode
        state = "activé" if self.science_mode else "désactivé"
        log.info("Mode science %s (session)", state)
        self._notify(f"Mode science {state} pour cette session.")


def main() -> int:
    _setup_logging()
    if not _single_instance():
        log.info("Chuchoteur est deja lance.")
        return 0

    settings = config.load_settings()
    app = ChuchoteurApp(settings)

    if not app.engine.ensure():
        log.error("Le moteur Pocket TTS n'a pas demarre.")
        ctypes.windll.user32.MessageBoxW(
            None,
            "Le moteur Pocket TTS n'a pas pu demarrer.\n\n"
            "Verifiez que le dossier tools/pocket-tts et le modele models/french sont presents, "
            "puis consultez logs/pocket-tts.log.",
            "Chuchoteur",
            0x10,
        )
        return 1

    # Pre-chauffage : charge les caches pour que le premier raccourci soit instantane.
    threading.Thread(
        target=lambda: list(stream_pcm("Bonjour.", port=settings["port"])),
        daemon=True,
    ).start()

    hotkey = Hotkey(settings["hotkey"], app.read)
    hotkey.start()
    hotkey.ready.wait(2.0)
    if hotkey.ok:
        log.info("Raccourci %s actif", settings["hotkey"])
    else:
        log.error("Raccourci indisponible : %s", hotkey.error)

    def _label(item) -> str:
        if app.player.is_playing:
            return "Arreter la lecture"
        return f"Lire la selection  ({settings['hotkey']})"

    menu = pystray.Menu(
        pystray.MenuItem("Ouvrir l'interface",
                         lambda icon, item: app._emit({"kind": "show"})),
        pystray.MenuItem(_label, lambda icon, item: app.read(), default=True),
        pystray.MenuItem("Tester la voix", lambda icon, item: app.test_voice()),
        pystray.MenuItem("Formules non prises en charge",
                         lambda icon, item: app.open_refusals()),
        pystray.MenuItem("Mode science (suppose AB2 = AB au carré)",
                         lambda icon, item: app.toggle_science(),
                         checked=lambda item: app.science_mode),
        pystray.MenuItem("Ouvrir le journal", lambda icon, item: os.startfile(config.APP_DIR / "logs")),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quitter", lambda icon, item: app.quit()),
    )
    app.icon = pystray.Icon("chuchoteur", _icon_image(), "Chuchoteur - lecture de la selection", menu)

    if not hotkey.ok:
        threading.Timer(1.0, lambda: app._notify(hotkey.error)).start()

    def on_ready(icon) -> None:
        try:
            icon.visible = True
            icon.notify(
                f"Chuchoteur pret. Selectionne du texte puis {settings['hotkey']}.",
                "Chuchoteur",
            )
        except Exception:
            pass
        if settings.get("announce_ready", True):
            threading.Thread(target=lambda: app.speak("Chuchoteur pret."), daemon=True).start()

    log.info("Chuchoteur %s demarre (raccourci %s, port %s)",
             __version__, settings["hotkey"], settings["port"])
    if app.science_mode:
        log.info("Mode science actif : un exposant perdu (AB2) est lu « AB au carre ».")
    _make_pystray_tolerant()

    ui = None
    try:
        from .ui import ChuchoteurUI
        ui = ChuchoteurUI(app)
        app.ui = ui
    except Exception:
        log.exception("Interface graphique indisponible, mode icone seule")

    try:
        if ui is not None:
            try:
                app.icon.run_detached(setup=on_ready)
            except Exception:
                log.exception("Icone detachee impossible, repli sur un fil")
                threading.Thread(
                    target=lambda: app.icon.run(setup=on_ready), daemon=True
                ).start()
            log.info("Interface ouverte")
            ui.run()
        else:
            app.icon.run(setup=on_ready)
    except Exception:
        log.exception("Icone de notification impossible")
        ctypes.windll.user32.MessageBoxW(
            None,
            "Impossible de creer l'icone de notification.\n"
            "Consultez logs/chuchoteur.log pour le detail.",
            "Chuchoteur",
            0x10,
        )
        return 1
    return 0
