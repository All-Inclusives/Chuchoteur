import sys
sys.path.insert(0, r"P:\U_Read_It_2_Me")
from chuchoteur.normalize_fr import normalize

cases = [
    "le 30e film",
    "le 1er janvier",
    "la 1re place",
    "en 1977",
    "de 1964-1977",
    "3,14",
    "42 %",
    "10 €",
    "n° 5",
    "Mary Poppins (1964)",
    "1 964",
    "il sort en 1977.",
]
for text in cases:
    print(f"{text!r:32} -> {normalize(text)!r}")
