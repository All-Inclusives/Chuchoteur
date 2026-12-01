"""Lecture audio en streaming (WASAPI/MME via sounddevice)."""
from __future__ import annotations

import logging
import queue
import threading
import time

import sounddevice as sd

log = logging.getLogger(__name__)


class Player:
    """Joue des chunks PCM 16 bits mono 24 kHz au fil de leur arrivée."""

    def __init__(self, samplerate: int = 24000, buffer_ms: int = 250):
        self.samplerate = samplerate
        self.buffer_bytes = int(samplerate * 2 * buffer_ms / 1000)
        self._queue: queue.Queue[bytes] = queue.Queue()
        self._pending = bytearray()
        self._stop = threading.Event()
        self._stream = None
        self._thread: threading.Thread | None = None
        self._playing = threading.Event()
        self._fed = 0
        self._played = 0
        try:
            out = sd.query_devices(kind="output")
            log.info("Sortie audio : %s (%.0f Hz)", out["name"], out["default_samplerate"])
        except Exception as exc:
            log.warning("Aucune sortie audio detectee : %s", exc)

    @property
    def is_playing(self) -> bool:
        return self._playing.is_set()

    def play(self, chunks) -> None:
        self.stop()
        self._stop = threading.Event()
        self._fed = 0
        self._played = 0
        self._thread = threading.Thread(target=self._run, args=(chunks,), daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        stream = self._stream
        if stream is not None:
            try:
                stream.abort()
            except Exception:
                pass
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
        self._pending.clear()
        self._playing.clear()

    def _callback(self, outdata, frames, time_info, status) -> None:
        need = frames * 2
        while len(self._pending) < need:
            try:
                self._pending += self._queue.get_nowait()
            except queue.Empty:
                break
        if len(self._pending) >= need:
            outdata[:] = bytes(self._pending[:need])
            del self._pending[:need]
            self._played += need
        else:
            data = bytes(self._pending)
            outdata[:] = data + b"\x00" * (need - len(data))
            self._played += len(data)
            self._pending.clear()

    def _run(self, chunks) -> None:
        stream = None
        try:
            stream = sd.RawOutputStream(
                samplerate=self.samplerate,
                channels=1,
                dtype="int16",
                blocksize=1200,
                callback=self._callback,
            )
            self._stream = stream
            stream.start()
            self._playing.set()
            pending = bytearray()
            for chunk in chunks:
                if self._stop.is_set():
                    break
                self._fed += len(chunk)
                pending += chunk
                if len(pending) >= self.buffer_bytes:
                    self._queue.put(bytes(pending))
                    pending.clear()
            if pending and not self._stop.is_set():
                self._queue.put(bytes(pending))
            deadline = time.time() + 120
            while not self._stop.is_set() and self._played < self._fed and time.time() < deadline:
                time.sleep(0.02)
            time.sleep(0.12)
        except Exception as exc:  # périphérique absent, etc.
            log.exception("Lecture audio impossible : %s", exc)
        finally:
            if stream is not None:
                try:
                    stream.stop()
                    stream.close()
                except Exception:
                    pass
            self._stream = None
            self._playing.clear()
