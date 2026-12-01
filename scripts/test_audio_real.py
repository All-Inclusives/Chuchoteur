from pathlib import Path
import sys, time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chuchoteur.audio import Player
from chuchoteur.tts import stream_pcm
import sounddevice as sd

dev = sd.query_devices(kind="output")
print("sortie par defaut:", dev["name"], "|", dev["default_samplerate"], "Hz")

p = Player()
t0 = time.time()
p.play(stream_pcm("Bonjour. Ceci est un test du Chuchoteur.", port=8766))
while not p.is_playing and time.time() - t0 < 4:
    time.sleep(0.01)
while p.is_playing and time.time() - t0 < 15:
    time.sleep(0.02)
print("lecture terminee en", round(time.time() - t0, 2), "s")
