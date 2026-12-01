"""Verification rapide d'une installation du Chuchoteur, sans interface.

Lance le moteur, synthetise une phrase, controle la sortie audio et les chemins,
puis s'arrete. Aucun son n'est joue, aucune fenetre ne s'ouvre.

    .venv\\Scripts\\python.exe scripts\\smoke_test.py
    .venv\\Scripts\\python.exe scripts\\smoke_test.py --port 8800
"""
from __future__ import annotations

import argparse
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from chuchoteur import __version__, config  # noqa: E402
from chuchoteur.engine import Engine, find_engine_exe  # noqa: E402
from chuchoteur.normalize_fr import normalize  # noqa: E402
from chuchoteur.tts import stream_pcm  # noqa: E402


def check(label: str, ok: bool, detail: str = "") -> bool:
    status = "OK " if ok else "KO "
    suffix = f" : {detail}" if detail else ""
    print(f"[{status}] {label}{suffix}")
    return ok


def main() -> int:
    parser = argparse.ArgumentParser(description="Verification d'installation")
    parser.add_argument("--port", type=int, default=8799,
                        help="port interne du moteur (8766 est reserve a l'application)")
    parser.add_argument("--text", default="Bonjour, je teste le Chuchoteur.")
    parser.add_argument("--keep-alive", action="store_true",
                        help="laisse le moteur demarre a la fin du test")
    args = parser.parse_args()

    ok = True
    settings = config.load_settings()
    model_config = Path(settings["model_config"])
    voice = Path(settings["voice"])

    ok &= check("version", True, f"{__version__} (Python {sys.version.split()[0]})")
    ok &= check("dossier application", config.APP_DIR.is_dir(), str(config.APP_DIR))
    ok &= check("config du modele", model_config.is_file(), str(model_config))
    ok &= check("voix", voice.is_file(), str(voice))

    exe = find_engine_exe(config.APP_DIR)
    ok &= check("moteur pocket-tts", exe is not None and exe.is_file(), str(exe))

    for module in ("audio", "hotkey", "selection", "ui", "wininput"):
        try:
            __import__(f"chuchoteur.{module}")
        except Exception as exc:  # noqa: BLE001 - on veut la cause exacte
            ok &= check(f"import chuchoteur.{module}", False, repr(exc))
        else:
            ok &= check(f"import chuchoteur.{module}", True)

    try:
        import sounddevice as sd

        device = sd.query_devices(kind="output")
        ok &= check("sortie audio", True, f"{device['name']} ({device['default_samplerate']:.0f} Hz)")
    except Exception as exc:  # noqa: BLE001
        ok &= check("sortie audio", False, repr(exc))

    sample = "Le 1er janvier 1977, 42 % des eleves."
    normalized = normalize(sample)
    ok &= check("normalisation", bool(normalized) and normalized != sample, normalized)

    log = Path(tempfile.gettempdir()) / "chuchoteur_smoke_engine.log"
    engine = Engine(args.port, str(model_config), str(voice), log,
                    quantize=settings.get("quantize", True))
    started_at = time.time()
    started = engine.ensure(timeout=180)
    ok &= check("demarrage du moteur", started, f"{time.time() - started_at:.1f} s (port {args.port})")

    if started:
        synth_at = time.time()
        try:
            total = sum(len(chunk) for chunk in stream_pcm(args.text, port=args.port, timeout=120))
        except Exception as exc:  # noqa: BLE001
            ok &= check("synthese", False, repr(exc))
        else:
            elapsed = time.time() - synth_at
            seconds = total / 48000
            ratio = seconds / elapsed if elapsed else 0.0
            ok &= check("synthese", total > 0,
                        f"{seconds:.2f} s d'audio en {elapsed:.2f} s ({ratio:.1f}x temps reel)")
            if not args.keep_alive:
                engine.stop()
    else:
        try:
            tail = log.read_text(encoding="utf-8", errors="replace").splitlines()[-8:]
            print("\n--- fin du journal moteur ---")
            print("\n".join(tail))
        except Exception:  # noqa: BLE001
            pass

    print("\nResultat :", "installation operationnelle" if ok else "des controles ont echoue")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
