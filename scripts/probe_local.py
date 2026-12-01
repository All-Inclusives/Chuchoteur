from pathlib import Path
import urllib.request, uuid, time, wave, io, sys

port = 8766
texts = [
  ("premier appel (chargement a froid)", "Bonjour. Ceci est le premier appel."),
  ("deuxieme appel (modele chaud)", "Le petit renard traverse la foret en silence. Il cherche un endroit chaud pour dormir."),
]
for label, text in texts:
    boundary = "----chuchoteur" + uuid.uuid4().hex
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"text\"\r\n\r\n{text}\r\n--{boundary}--\r\n").encode()
    req = urllib.request.Request(f"http://127.0.0.1:{port}/tts", data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    t0=time.time(); resp=urllib.request.urlopen(req, timeout=180)
    first=resp.read(8192); t1=time.time(); rest=resp.read(); t2=time.time()
    data=first+rest
    dur=(len(data)-44)/48000
    print(f"{label}: TTFB={t1-t0:.2f}s  total={t2-t0:.2f}s  audio={dur:.2f}s  RTF={dur/(t2-t0):.2f}x")
    open(str(Path(__file__).resolve().parents[1] / "samples" / f"local_test_{texts.index((label,text))}.wav"),"wb").write(data)
