"""Gestion du moteur Pocket TTS local (processus enfant, 100 % hors ligne)."""
from __future__ import annotations

import os
import subprocess
import time
import urllib.request
from pathlib import Path

from . import config

CREATE_NO_WINDOW = 0x08000000


def find_engine_exe(app_dir: Path) -> Path | None:
    base = app_dir / "tools" / "pocket-tts"
    if not base.exists():
        return None
    hits = sorted(base.rglob("pocket-tts.exe"))
    return hits[0] if hits else None


class Engine:
    def __init__(self, port: int, model_config: str, voice: str, log_path: Path,
                 quantize: bool = True):
        self.port = port
        self.model_config = model_config
        self.voice = voice
        self.log_path = log_path
        self.quantize = quantize
        self.exe = find_engine_exe(config.APP_DIR)
        self.proc: subprocess.Popen | None = None

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def healthy(self) -> bool:
        try:
            with urllib.request.urlopen(self.base_url + "/health", timeout=1.5) as resp:
                return resp.status == 200 and b"healthy" in resp.read(200)
        except Exception:
            return False

    def ensure(self, timeout: float = 90.0) -> bool:
        """Démarre le serveur si nécessaire et attend qu'il réponde."""
        if self.healthy():
            return True
        if self.exe is None:
            return False
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        log = open(self.log_path, "ab", buffering=0)
        env = os.environ.copy()
        env["HF_HOME"] = str(config.DATA_DIR / "empty-cache")
        env["HF_HUB_CACHE"] = str(config.DATA_DIR / "empty-cache" / "hub")
        args = [
            str(self.exe), "serve",
            "--host", "127.0.0.1",
            "--port", str(self.port),
            "--config", self.model_config,
            "--default-voice", self.voice,
        ]
        if self.quantize:
            args.append("--quantize")
        self.proc = subprocess.Popen(
            args,
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=CREATE_NO_WINDOW,
            env=env,
            cwd=str(config.APP_DIR),
        )
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.proc.poll() is not None:
                return False
            if self.healthy():
                return True
            time.sleep(0.2)
        return False

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except Exception:
                self.proc.kill()
