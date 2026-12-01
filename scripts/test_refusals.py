import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chuchoteur.normalize_fr import normalize, normalize_report

text = "Théorème de Pythagore — Si un triangle ABC est rectangle en C, alors AB2 = AC2 + BC2."
out, refs = normalize_report(text)
print("SORTIE :", out)
print("REFUS  :", refs)
print()
print("sans refus :", normalize("a² + b² = c²"))
out2, refs2 = normalize_report(r"$\frac{3}{4}$")
print("latex :", out2, refs2)
