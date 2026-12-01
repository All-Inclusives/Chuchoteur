"""Test du lecteur audio sans son : faux peripherique qui consomme les callbacks."""
import sys
from pathlib import Path
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chuchoteur import audio, tts  # noqa: E402


class FakeStream:
    last = None

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.consumed = 0
        self._running = False
        FakeStream.last = self

    def start(self):
        self._running = True
        threading.Thread(target=self._pump, daemon=True).start()

    def _pump(self):
        while self._running:
            buf = bytearray(2048)
            self.kwargs["callback"](buf, 1024, None, None)
            self.consumed += len(buf)
            time.sleep(1024 / 24000)

    def stop(self):
        self._running = False

    def close(self):
        self._running = False

    def abort(self):
        self._running = False


class FakeSD:
    RawOutputStream = FakeStream


audio.sd = FakeSD()

expected = 0
player = audio.Player(buffer_ms=100)
chunks = []
for chunk in tts.stream_pcm("Bonjour, ceci est un test du lecteur audio.", port=8767):
    chunks.append(chunk)
expected = sum(len(c) for c in chunks)
print(f"PCM recu: {expected} octets ({expected/48000:.2f}s)")

player.play(iter(chunks))
t0 = time.time()
while not player.is_playing and time.time() - t0 < 2:
    time.sleep(0.01)
while player.is_playing and time.time() - t0 < 12:
    time.sleep(0.02)
time.sleep(0.3)

fake = FakeStream.last
print("flux ouvert avec:", {k: v for k, v in fake.kwargs.items() if k != "callback"})
print(f"octets consommes par le peripherique: {fake.consumed}")
print("ratio (incl. silence):", round(fake.consumed / expected, 2) if expected else "-")
