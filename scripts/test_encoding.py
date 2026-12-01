import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chuchoteur.normalize_fr import normalize
cases = [
    "a&sup2; + b&sup2; = c&sup2;",
    "a&#178; + b&#178; = c&#178;",
    "a<sup>2</sup> + b<sup>2</sup> = c<sup>2</sup>",
    "a\u200b\u00b2 + b\u00b2 = c\u00b2",
    "H<sub>2</sub>O",
    "a\u00b9",
    "3 &times; 4 = 12",
    "&radic;16 = 4",
]
for t in cases:
    print(f"{t!r:45} -> {normalize(t)!r}")
