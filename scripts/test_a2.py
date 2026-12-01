import sys
sys.path.insert(0, r"P:\U_Read_It_2_Me")
from chuchoteur.normalize_fr import normalize
for t in ["a2 = 4", "a² + b² = c²", "J'ai un A4.", "AB2", "x2", "av. J.-C."]:
    print(f"{t!r:22} -> {normalize(t)!r}")
