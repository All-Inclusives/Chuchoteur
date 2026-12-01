"""Verifie la verbalisation maths + romains et produit des echantillons."""
import sys
from pathlib import Path
import time
import urllib.request
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chuchoteur.normalize_fr import normalize  # noqa: E402

PORT = 8768

CASES = [
    "a² + b² = c²",
    "Le théorème de Pythagore : dans un triangle rectangle, a² + b² = c².",
    "XIXe siècle",
    "Louis XIV",
    "chapitre IV",
    "XXIe siècle",
    "3 × 4 = 12",
    "√2",
    "x ≤ 5",
    "x^2 + 1",
    "2de Guerre mondiale",
    "Mary Poppins (1964)",
    "La Seconde Guerre mondiale",
]

for case in CASES:
    print(f"{case!r:70} -> {normalize(case)!r}")

print()


def synth(text: str, out: str) -> float:
    boundary = "----probe" + uuid.uuid4().hex
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"text\"\r\n\r\n"
            f"{text}\r\n--{boundary}--\r\n").encode("utf-8")
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/tts", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    data = urllib.request.urlopen(req, timeout=120).read()
    open(out, "wb").write(data)
    return (len(data) - 44) / 48000


PYTHAGORE = "Le théorème de Pythagore : dans un triangle rectangle, a² + b² = c²."
ROMAINS = "Le XIXe siècle, Louis XIV, le chapitre IV et le XXIe siècle."

d1 = synth(PYTHAGORE, str(Path(__file__).resolve().parents[1] / "samples" / "maths_brut.wav"))
d2 = synth(normalize(PYTHAGORE), str(Path(__file__).resolve().parents[1] / "samples" / "maths_normalise.wav"))
d3 = synth(normalize(ROMAINS), str(Path(__file__).resolve().parents[1] / "samples" / "romains.wav"))
print(f"Pythagore brut       : {d1:.2f}s")
print(f"Pythagore normalise  : {d2:.2f}s")
print(f"Romains normalises   : {d3:.2f}s")
