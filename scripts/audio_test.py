"""Test audio reel : synthese puis lecture sur la sortie par defaut.

Utilise le meme chemin de code que l'application (`Player` + flux PCM du moteur),
mais sans interface ni icone. A lancer quand on peut entendre le son.

    .venv\\Scripts\\python.exe scripts\\audio_test.py
    .venv\\Scripts\\python.exe scripts\\audio_test.py --text "Un, deux, trois."
"""
from __future__ import annotations

import argparse
import logging
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from chuchoteur import config  # noqa: E402
from chuchoteur.audio import Player  # noqa: E402
from chuchoteur.engine import Engine  # noqa: E402
from chuchoteur.tts import stream_pcm  # noqa: E402

DEFAULT_TEXT = "Bonjour. Ceci est un test audio du Chuchoteur. Un, deux, trois."


class Collector(logging.Handler):
    """Recupere les avertissements et erreurs emis pendant la lecture."""

    def __init__(self) -> None:
        super().__init__(level=logging.WARNING)
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


def check(label: str, ok: bool, detail: str = "") -> bool:
    print(f"[{'OK ' if ok else 'KO '}] {label}{(' : ' + detail) if detail else ''}")
    return ok


def main() -> int:
    parser = argparse.ArgumentParser(description="Test de lecture audio")
    parser.add_argument("--port", type=int, default=8799)
    parser.add_argument("--text", default=DEFAULT_TEXT)
    parser.add_argument("--keep-alive", action="store_true",
                        help="laisse le moteur demarre apres le test")
    args = parser.parse_args()

    settings = config.load_settings()
    collector = Collector()
    logging.getLogger().addHandler(collector)
    logging.getLogger().setLevel(logging.INFO)

    engine = Engine(
        args.port,
        settings["model_config"],
        settings["voice"],
        Path(tempfile.gettempdir()) / "chuchoteur_audio_test_engine.log",
        quantize=settings.get("quantize", True),
    )
    if not engine.ensure(timeout=180):
        check("demarrage du moteur", False, "voir le journal dans %TEMP%")
        return 1
    check("demarrage du moteur", True, f"port {args.port}")

    player = Player(buffer_ms=settings["buffer_ms"])
    counters: dict[str, int] = {}

    def counted(chunks):
        total = 0
        for chunk in chunks:
            total += len(chunk)
            yield chunk
        counters["bytes"] = total

    started_at = time.time()
    player.play(counted(stream_pcm(args.text, port=args.port, timeout=120)))

    while not player.is_playing and time.time() - started_at < 10:
        time.sleep(0.01)
    if not player.is_playing:
        check("ouverture du flux audio", False, "le flux n'a pas demarre")
        engine.stop()
        return 1
    played_from = time.time()

    limit = played_from + 60
    while player.is_playing and time.time() < limit:
        time.sleep(0.02)
    played_for = time.time() - played_from

    total_bytes = counters.get("bytes", 0)
    expected = total_bytes / 48000
    check("lecture audio", total_bytes > 0, f"{total_bytes} octets PCM")
    check("duree de lecture", abs(played_for - expected) < max(0.6, expected * 0.35),
          f"{played_for:.2f} s mesurees pour {expected:.2f} s d'audio")
    check("aucune erreur audio", not collector.records,
          "; ".join(f"{r.levelname}: {r.getMessage()}" for r in collector.records) or "aucune")

    try:
        import sounddevice as sd

        device = sd.query_devices(kind="output")
        print(f"\nSortie utilisee : {device['name']} ({device['default_samplerate']:.0f} Hz)")
    except Exception:  # noqa: BLE001
        pass

    if args.keep_alive:
        print(f"Moteur laisse actif sur le port {args.port}.")
    else:
        engine.stop()
    print("Termine.")
    return 0 if total_bytes > 0 and not collector.records else 1


if __name__ == "__main__":
    raise SystemExit(main())
