"""Configuration et chemins du Chuchoteur."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def _app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def _is_writable(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".write_probe"
        probe.write_text("1", encoding="utf-8")
        probe.unlink()
        return True
    except Exception:
        return False


APP_DIR = _app_dir()
# Les ressources (modèle, moteur, Assets) restent à côté de l'exécutable.
# Les données modifiables (réglages, journaux) vont dans le profil si le
# dossier de l'application est en lecture seule.
DATA_DIR = (APP_DIR if _is_writable(APP_DIR)
            else Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Chuchoteur")
DATA_DIR.mkdir(parents=True, exist_ok=True)
SETTINGS_PATH = DATA_DIR / "settings.json"

DEFAULTS = {
    "hotkey": "ctrl+alt+f9",
    "port": 8766,
    "model_config": "models/french/config.portable.yaml",
    "voice": "models/french/estelle.safetensors",
    "buffer_ms": 250,
    "quantize": True,
    "use_uia": False,
    "log_text": False,
    "science_mode": False,
}


def _abs(value: str) -> str:
    path = Path(value)
    return str(path if path.is_absolute() else (APP_DIR / path))


def load_settings() -> dict:
    data = dict(DEFAULTS)
    if SETTINGS_PATH.exists():
        try:
            data.update(json.loads(SETTINGS_PATH.read_text(encoding="utf-8")))
        except Exception:
            pass
    data["model_config"] = _abs(data["model_config"])
    data["voice"] = _abs(data["voice"])
    return data


_USER_KEYS = ("hotkey", "port", "quantize", "buffer_ms", "use_uia", "log_text", "science_mode")


def save_settings(data: dict) -> None:
    """N'écrit que les réglages utilisateur (jamais les chemins du modèle)."""
    payload = {key: data[key] for key in _USER_KEYS if key in data}
    SETTINGS_PATH.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
