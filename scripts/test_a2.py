import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chuchoteur.normalize_fr import normalize
for t in ["a2 = 4", "a² + b² = c²", "J'ai un A4.", "AB2", "x2", "av. J.-C."]:
    print(f"{t!r:22} -> {normalize(t)!r}")
