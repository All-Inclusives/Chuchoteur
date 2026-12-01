"""Corpus CM1 -> Terminale : verifie ce qui est verbalise et ce qui est refuse."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chuchoteur.normalize_fr import normalize  # noqa: E402

REFUS = "formule non prise en charge"

CORPUS = [
    ("CM1", "3 + 4 = 7"),
    ("CM1", "12 - 5 = 7"),
    ("CM1", "6 × 7 = 42"),
    ("CM1", "20 ÷ 4 = 5"),
    ("CM1", "La moitié de 10, c'est 5."),
    ("CM2", "3/4 d'un gâteau"),
    ("CM2", "1 250 + 750 = 2 000"),
    ("CM2", "Un rectangle de 5 cm sur 3 cm."),
    ("6e", "Le périmètre d'un rectangle, c'est 2 × (L + l)."),
    ("6e", "12,5 % de 80"),
    ("6e", "L'aire d'un carré de côté 4 cm est 4 × 4 = 16 cm²."),
    ("5e", "a² + b² = c²"),
    ("5e", "3x + 2 = 11"),
    ("5e", "L'aire d'un disque, c'est π × r²."),
    ("4e", "x² - 5x + 6 = 0"),
    ("4e", "√16 = 4"),
    ("4e", "AB/AC = AD/AE"),
    ("4e", "x2 + 1 = 0"),
    ("6e", "Le siège de Troie a lieu vers 1180 av. J.-C."),
    ("6e", "Le principat d'Auguste commence en 27 av. J.-C."),
    ("3e", "cos(60°) = 0,5"),
    ("3e", "2³ = 8"),
    ("3e", "La racine carrée de 25 est 5."),
    ("2de", "f(x) = 2x + 1"),
    ("2de", "L'intervalle [0;1]"),
    ("2de", "Le vecteur AB = (3; 4)"),
    ("1re", "La dérivée de x² est 2x."),
    ("1re", "e^x"),
    ("Tle", "∫₀¹ x² dx"),
    ("Tle", "lim x→0 de sin(x)/x = 1"),
    ("Tle", "z = a + bi"),
    ("Tle", "La somme de 1 à n : ∑ k"),
]

refused = 0
for level, text in CORPUS:
    out = normalize(text)
    is_refused = REFUS in out
    refused += is_refused
    flag = "REFUS" if is_refused else "ok   "
    print(f"[{level:3}] {flag} {text}")
    print(f"          -> {out}")

print(f"\nRefuses : {refused}/{len(CORPUS)}")
