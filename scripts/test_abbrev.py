import sys
sys.path.insert(0, r"P:\U_Read_It_2_Me")
from chuchoteur.normalize_fr import normalize
for t in ["a²", "a2 + b2 = c2", "x2 + 1 = 0", "1180 av. J.-C.",
          "27 av. J.-C.", "en 476 apr. J.-C.", "J.-C."]:
    print(f"{t!r:28} -> {normalize(t)!r}")
