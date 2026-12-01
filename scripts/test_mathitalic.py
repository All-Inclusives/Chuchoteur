import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chuchoteur.normalize_fr import normalize
cases = [
    "𝐴𝐵² = 𝐴𝐶² + 𝐵𝐶²",
    "𝐴𝐵2 = 𝐴𝐶2 + 𝐵𝐶2",
    "AB2 = AC2 + BC2",
    "AB² = AC² + BC²",
    "a² + b² = c²",
    "𝑥² + 1",
    "J'ai un A4.",
    "H2O",
    "2 × 3 = 6",
]
for t in cases:
    print(f"{t!r:38} -> {normalize(t)!r}")
