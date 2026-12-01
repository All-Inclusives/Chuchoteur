"""Compare la duree audio produite pour des nombres en chiffres vs en mots."""
import sys
import time
import urllib.request
import uuid

PORT = 8766
TEXTS = {
    "chiffres": "Le film sort en 1977.",
    "mots": "Le film sort en mille neuf cent soixante-dix-sept.",
    "ordinal_chiffres": "C'est le 30e film de Disney.",
    "ordinal_mots": "C'est le trentieme film de Disney.",
    "date_complete_chiffres": "Mary Poppins (1964) et L'Apprentie sorciere (1971) sortent en 1977.",
    "date_complete_mots": ("Mary Poppins, mille neuf cent soixante-quatre, et L'Apprentie sorciere, "
                           "mille neuf cent soixante-et-onze, sortent en mille neuf cent soixante-dix-sept."),
}


def synth(text: str) -> float:
    boundary = "----probe" + uuid.uuid4().hex
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"text\"\r\n\r\n"
            f"{text}\r\n--{boundary}--\r\n").encode("utf-8")
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/tts", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    t0 = time.time()
    data = urllib.request.urlopen(req, timeout=120).read()
    elapsed = time.time() - t0
    return (len(data) - 44) / 48000, elapsed


for label, text in TEXTS.items():
    duration, elapsed = synth(text)
    print(f"{label:24} {duration:5.2f}s audio  (genere en {elapsed:.2f}s)  | {text[:60]}")
