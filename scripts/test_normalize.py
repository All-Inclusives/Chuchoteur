"""Normalise le texte de l'exemple et produit un echantillon audio."""
import sys
from pathlib import Path
import time
import urllib.request
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chuchoteur.normalize_fr import normalize  # noqa: E402

TEXT = (
    "Peter et Elliott le dragon (Pete's Dragon) est le 30e long-métrage d'animation "
    "des studios Disney. Mêlant animation et prises de vues réelles comme Mary Poppins "
    "(1964) et L'Apprentie sorcière (1971), il est réalisé par Don Chaffey et sort en 1977."
)

normalized = normalize(TEXT)
print("=== normalise ===")
print(normalized)
print()


def synth(text: str, out: str) -> float:
    boundary = "----probe" + uuid.uuid4().hex
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"text\"\r\n\r\n"
            f"{text}\r\n--{boundary}--\r\n").encode("utf-8")
    req = urllib.request.Request(
        "http://127.0.0.1:8766/tts", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    t0 = time.time()
    data = urllib.request.urlopen(req, timeout=120).read()
    open(out, "wb").write(data)
    return (len(data) - 44) / 48000


d1 = synth(TEXT, str(Path(__file__).resolve().parents[1] / "samples" / "date_brut.wav"))
d2 = synth(normalized, str(Path(__file__).resolve().parents[1] / "samples" / "date_normalise.wav"))
print(f"brut      : {d1:.2f}s -> samples/date_brut.wav")
print(f"normalise : {d2:.2f}s -> samples/date_normalise.wav")
