"""Tests sans interface : presse-papier, raccourci, TTS, peripheriques audio."""
import sys
from pathlib import Path
import time
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chuchoteur import selection, hotkey, tts  # noqa: E402

print("--- moteur ---")
try:
    with urllib.request.urlopen("http://127.0.0.1:8766/health", timeout=3) as r:
        print("health:", r.read(100).decode())
except Exception as exc:
    print("health KO:", exc)

print("\n--- presse-papier ---")
sample = "Test Chuchoteur : Éàçù, 42 %"
selection.write_clipboard(sample)
print("relu:", repr(selection.read_clipboard()))

print("\n--- raccourci global ---")
h = hotkey.Hotkey("ctrl+alt+r", lambda: print("  (raccourci declenche)"))
h.start()
h.ready.wait(3)
print("enregistre:", h.ok, "| erreur:", h.error or "-")

print("\n--- synthese ---")
t0 = time.time()
data = b"".join(tts.stream_pcm("Bonjour, ceci est un test du Chuchoteur.", port=8766))
elapsed = time.time() - t0
print(f"octets PCM: {len(data)}  duree: {len(data)/48000:.2f}s  temps: {elapsed:.2f}s")

print("\n--- peripheriques audio ---")
try:
    import sounddevice as sd
    print(sd.query_devices())
except Exception as exc:
    print("audio KO:", exc)
