import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chuchoteur.normalize_fr import normalize, normalize_report

for assume in (False, True):
    print(f"--- science_mode={assume} ---")
    for t in ["AB2 = AC2 + BC2", "a2 + b2 = c2", "AB4 = AC4", "J'ai un A4.", "x2 + 1 = 0"]:
        out, refs = normalize_report(t, assume_square=assume)
        print(f"  {t!r:22} -> {out!r}  refus={refs}")
