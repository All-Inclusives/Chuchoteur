from pathlib import Path
import urllib.request, uuid, time, wave, io

text = ("Le petit renard traverse la forêt en silence. "
        "Il cherche un endroit chaud pour dormir, et il écoute le vent dans les branches. "
        "Demain, il ira boire au ruisseau avec ses amis.")

boundary = "----chuchoteur" + uuid.uuid4().hex
parts = []
parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"text\"\r\n\r\n{text}\r\n".encode())
parts.append(f"--{boundary}--\r\n".encode())
body = b"".join(parts)

req = urllib.request.Request("http://127.0.0.1:8765/tts", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
t0 = time.time()
resp = urllib.request.urlopen(req, timeout=120)
first = resp.read(8192)
t1 = time.time()
rest = resp.read()
t2 = time.time()
data = first + rest
open(str(Path(__file__).resolve().parents[1] / "samples" / "serve_test.wav"), "wb").write(data)

print(f"TTFB (premier chunk) : {t1-t0:.2f} s")
print(f"Total                : {t2-t0:.2f} s")
print(f"Octets               : {len(data)}")
print(f"Premiers octets      : {first[:44]!r}")
w = wave.open(io.BytesIO(data))
print(f"Duree                : {w.getnframes()/w.getframerate():.2f} s  {w.getframerate()} Hz  {w.getnchannels()} ch")
