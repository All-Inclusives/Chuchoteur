"""Normalisation du texte français avant synthèse (dates, nombres, ordinaux)."""
from __future__ import annotations

import html
import re
import unicodedata

from num2words import num2words


def _int(n: int) -> str:
    return num2words(n, lang="fr")


def _ordinal(n: int, feminine: bool = False) -> str:
    if n == 1:
        return "première" if feminine else "premier"
    return num2words(n, lang="fr", to="ordinal")


def _number(value: str) -> str:
    value = value.replace("\u00a0", " ").replace("\u202f", " ")
    if "," in value or "." in value:
        whole, frac = re.split(r"[.,]", value, maxsplit=1)
        return f"{_int(int(whole))} virgule {_int(int(frac))}"
    return _int(int(value))


_ROMAN_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
_ROMAN_STRICT = re.compile(r"^M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})$")


def _roman_value(token: str) -> int | None:
    if not token or not _ROMAN_STRICT.match(token.upper()):
        return None
    total, prev = 0, 0
    for char in reversed(token.upper()):
        value = _ROMAN_VALUES[char]
        if value < prev:
            total -= value
        else:
            total += value
            prev = value
    return total if 0 < total <= 3999 else None


def _roman_numerals(text: str) -> str:
    """Chiffres romains : ordinaux pour les siècles, cardinaux pour les rois/chapitres."""
    text = re.sub(r"\bIer\b", "premier", text)
    text = re.sub(r"\bIre\b", "première", text)

    def century(match):
        value = _roman_value(match.group(1))
        return _ordinal(value) if value else match.group(0)

    text = re.sub(r"\b([IVXLCDM]{2,})\s*(?:e|ème|eme)\b", century, text)

    def numbered(match):
        value = _roman_value(match.group(2))
        return f"{match.group(1)} {_int(value)}" if value else match.group(0)

    text = re.sub(
        r"\b(chapitre|acte|tome|livre|partie|section|annexe|cycle)\s+([IVXLCDM]+)\b",
        numbered, text, flags=re.IGNORECASE,
    )
    text = re.sub(
        r"\b(Louis|Henri|Charles|François|Philippe|Jean|Paul|Benoît|Pie|Clément|Léon|"
        r"Grégoire|Innocent|Urbain|Alexandre|Nicolas|Frédéric|Guillaume|Édouard)\s+"
        r"([IVXLCDM]+)\b",
        numbered, text,
    )
    text = re.sub(
        r"\b(page|pages|tome|volume)\s+([ivxlcdm]+)\b",
        lambda m: (f"{m.group(1)} {_int(_roman_value(m.group(2)))}"
                   if _roman_value(m.group(2)) else m.group(0)),
        text, flags=re.IGNORECASE,
    )
    # Romains autonomes de 3 caractères ou plus (XIV, XIX, MMXXIV) : évite CD, IV, VI...
    text = re.sub(
        r"\b([IVXLCDM]{3,})\b",
        lambda m: _int(_roman_value(m.group(1))) if _roman_value(m.group(1)) else m.group(0),
        text,
    )
    return text


def _looks_mathematical(text: str) -> bool:
    return bool(re.search(r"[²³⁴⁵⁶⁷⁸⁹⁰√×÷=≠≤≥≈±^]", text))


_REFUSAL_TEXT = "formule non prise en charge"
_UNSUPPORTED = (
    (re.compile(r"\$[^$]*\$"), "notation LaTeX"),
    (re.compile(r"\\[a-zA-Z]+"), "notation LaTeX"),
    (re.compile(r"[∫∑∏∮∂∇]"), "opérateur mathématique avancé"),
    (re.compile(r"\b(?:lim|det)\b"), "limite ou déterminant"),
    (re.compile(r"\([^()]*[+×÷/][^()]*\)"), "parenthèses calculées"),
)

# Exposant perdu à la sélection : a2 + b2 = c2 ou AB2 = AC2 + BC2.
_EXPONENT_PATTERN = re.compile(
    r"\b[A-Za-z]{1,4}\d{1,2}(?:\s*[+\-=×÷]\s*(?:[A-Za-z]{1,4}\d{1,2}|\d+))+\b"
)


def _refuse_ambiguous_exponents(text: str, assume_square: bool = False) -> tuple[str, list[tuple[str, str]]]:
    """Exposant perdu : refus par défaut, ou supposé carré/cube en mode science."""
    found: list[tuple[str, str]] = []
    if not _looks_mathematical(text):
        return text, found
    if assume_square:
        def assume(match):
            word = "au carré" if match.group(2) == "2" else "au cube"
            return f"{match.group(1)} {word}"
        text = re.sub(r"\b([A-Za-z]{1,4})([23])\b", assume, text)

    def replace_run(match):
        found.append((match.group(0).strip(), "exposant ambigu"))
        return f" {_REFUSAL_TEXT} "

    text = _EXPONENT_PATTERN.sub(replace_run, text)

    def replace_token(match):
        found.append((match.group(0), "exposant ambigu"))
        return f" {_REFUSAL_TEXT} "

    text = re.sub(r"\b[A-Za-z]{1,4}\d{1,2}\b", replace_token, text)
    return text, found


def _clean_encoding(text: str) -> str:
    """Nettoie les résidus d'encodage : entités HTML, balises <sup>/<sub>, invisibles."""
    text = text.replace("\u200b", "").replace("\ufeff", "").replace("\u00ad", "")
    text = re.sub(r"[\ufe00-\ufe0f]", "", text)
    text = re.sub(r"<sup>\s*([^<]{1,4})\s*</sup>", r"^\1", text, flags=re.IGNORECASE)
    text = re.sub(r"<sub>\s*([^<]{1,4})\s*</sub>",
                  lambda m: f" indice {m.group(1)} ", text, flags=re.IGNORECASE)
    if "&" in text:
        text = html.unescape(text)
    return text


_SUPERSCRIPT_WORDS = {
    "⁰": " puissance zéro ", "¹": " puissance un ", "²": " au carré ",
    "³": " au cube ", "⁴": " puissance quatre ", "⁵": " puissance cinq ",
    "⁶": " puissance six ", "⁷": " puissance sept ", "⁸": " puissance huit ",
    "⁹": " puissance neuf ", "ⁿ": " puissance n ",
}


def _prepare(text: str) -> str:
    """Superscripts avant NFKC, puis Unicode mathématique -> ASCII."""
    text = _clean_encoding(text)
    for char, words in _SUPERSCRIPT_WORDS.items():
        text = text.replace(char, words)
    text = text.replace("½", " un demi ").replace("¼", " un quart ").replace("¾", " trois quarts ")
    # NFKC : 𝐴 -> A, Ｂ -> B, ２ -> 2, ﬁ -> fi...
    return unicodedata.normalize("NFKC", text)


def _abbreviations(text: str) -> str:
    """Abréviations historiques courantes."""
    text = re.sub(
        r"\b(av|apr|ap)\.?\s*J\.?\s*-?\s*C\.?\b",
        lambda m: ("avant Jésus-Christ" if m.group(1).lower().startswith("av")
                   else "après Jésus-Christ"),
        text, flags=re.IGNORECASE,
    )
    text = re.sub(r"\bJ\.?\s*-?\s*C\.?\b", "Jésus-Christ", text)
    return text


def _refuse_unsupported(text: str, assume_square: bool = False) -> tuple[str, list[tuple[str, str]]]:
    """Remplace les notations hors périmètre par une annonce claire."""
    found: list[tuple[str, str]] = []
    patterns = list(_UNSUPPORTED)
    if not assume_square:
        patterns.append((_EXPONENT_PATTERN, "exposant perdu (AB2)"))
    for pattern, reason in patterns:
        def replace(match):
            found.append((match.group(0).strip(), reason))
            return f" {_REFUSAL_TEXT} "
        text = pattern.sub(replace, text)
    return text, found


_UNIT_REPLACEMENTS = (
    ("km/h", "kilomètres par heure"),
    ("m/s", "mètres par seconde"),
    ("cm²", "centimètres carrés"),
    ("km²", "kilomètres carrés"),
    ("m²", "mètres carrés"),
    ("cm³", "centimètres cubes"),
    ("m³", "mètres cubes"),
    ("°C", "degrés Celsius"),
    ("kg", "kilogrammes"),
)


_UNIT_WORDS = {
    "cm": "centimètres", "mm": "millimètres", "km": "kilomètres",
    "kg": "kilogrammes", "mg": "milligrammes", "mL": "millilitres",
    "L": "litres", "g": "grammes",
}


def _units(text: str) -> str:
    for unit, words in _UNIT_REPLACEMENTS:
        text = text.replace(unit, f" {words} ")
    text = re.sub(r"(?<=\d)\s*(cm|mm|km|kg|mg|mL|L|g)\b",
                  lambda m: f" {_UNIT_WORDS[m.group(1)]} ", text)
    return text


_FUNCTIONS = {
    "cos": "cosinus", "sin": "sinus", "tan": "tangente",
    "ln": "logarithme népérien", "log": "logarithme", "exp": "exponentielle",
}


def _functions(text: str) -> str:
    """cos(60°) -> cosinus de 60°."""
    return re.sub(
        r"\b(cos|sin|tan|ln|log|exp)\s*\(([^()]*)\)",
        lambda m: f"{_FUNCTIONS[m.group(1)]} de {m.group(2)}",
        text,
    )


def _math_symbols(text: str) -> str:
    """Symboles mathématiques courants -> mots français."""
    text = text.replace("²", " au carré ").replace("³", " au cube ")
    text = text.replace("¹", " puissance un ")
    text = re.sub(r"[\u2070\u2074-\u2079]",
                  lambda m: f" puissance {ord(m.group(0)) - 0x2070} ", text)
    text = text.replace("ⁿ", " puissance n ")
    text = re.sub(r"[₀-₉]", lambda m: f" indice {ord(m.group(0)) - 0x2080} ", text)
    text = text.replace("ₙ", " indice n ")

    def power(match):
        token = match.group(1)
        if token == "2":
            return " au carré "
        if token == "3":
            return " au cube "
        if token.isdigit():
            return f" puissance {_int(int(token))} "
        return f" puissance {token} "

    text = re.sub(r"\^\{?([a-zA-Z0-9]+)\}?", power, text)
    replacements = {
        "√": " racine carrée de ", "π": " pi ", "×": " fois ", "÷": " divisé par ",
        "±": " plus ou moins ", "∞": " infini ", "∈": " appartient à ", "→": " donne ",
        "−": " moins ", "½": " un demi ", "¼": " un quart ", "¾": " trois quarts ",
        "°": " degrés ",
        "α": " alpha ", "β": " bêta ", "θ": " thêta ", "λ": " lambda ",
        "μ": " mu ", "σ": " sigma ", "ω": " oméga ", "Δ": " delta ",
        "∪": " union ", "∩": " intersection ", "⊂": " inclus dans ",
        "⊆": " inclus ou égal à ", "∅": " ensemble vide ",
        "ℝ": " R ", "ℕ": " N ", "ℤ": " Z ", "ℚ": " Q ", "ℂ": " C ",
    }
    for symbol, words in replacements.items():
        text = text.replace(symbol, words)
    text = text.replace("≤", " est inférieur ou égal à ")
    text = text.replace("≥", " est supérieur ou égal à ")
    text = text.replace("≠", " est différent de ")
    text = text.replace("≈", " est environ égal à ")
    text = re.sub(r"(?<![=<>!])\s*=\s*(?![=<>])", " est égal à ", text)
    text = re.sub(r"(?<![+\-])\s*\+\s*(?![+\-])", " plus ", text)
    text = re.sub(r"\s*<\s*", " est inférieur à ", text)
    text = re.sub(r"\s*>\s*", " est supérieur à ", text)
    return text


def _ordinal_digits(n: int, suffix: str) -> str:
    if suffix == "de":
        return "seconde" if n == 2 else _ordinal(n, feminine=True)
    return _ordinal(n, feminine=suffix in ("re", "nde"))


def normalize_report(text: str, assume_square: bool = False) -> tuple[str, list[tuple[str, str]]]:
    """Normalise le texte et renvoie aussi les formules refusées (extrait, raison)."""
    refusals: list[tuple[str, str]] = []
    text = _prepare(text)
    text = _abbreviations(text)
    text, found = _refuse_unsupported(text, assume_square)
    refusals += found
    text, found = _refuse_ambiguous_exponents(text, assume_square)
    refusals += found
    text = _roman_numerals(text)

    # Parenthèses -> virgules : pauses naturelles, sauf dans une formule mathématique.
    if not _looks_mathematical(text):
        text = text.replace("(", ", ").replace(")", ", ")

    text = _units(text)
    text = _functions(text)
    text = _math_symbols(text)

    # Fractions simples : 3/4 (mais pas les dates 12/05/2024).
    text = re.sub(r"\b(\d{1,2})\s*/\s*(\d{1,2})\b(?!\s*/)",
                  lambda m: f"{_int(int(m.group(1)))} sur {_int(int(m.group(2)))}", text)

    # Séparateurs de milliers : 1 964 / 1 964 / 1 964.
    text = re.sub(r"(?<=\d)[ \u00a0\u202f](?=\d{3}\b)", "", text)

    # Plages d'années : 1964-1977 (le « de » éventuel est déjà dans le texte).
    text = re.sub(
        r"\b(\d{4})\s*[-–]\s*(\d{4})\b",
        lambda m: f"{_int(int(m.group(1)))} à {_int(int(m.group(2)))}",
        text,
    )

    # « 2de » = seconde (et non « deux de »).
    text = re.sub(r"\b2de\b", "seconde", text, flags=re.IGNORECASE)

    # Ordinaux : 1er, 1re, 2e, 30e, 2eme, 3ème, 2nde.
    text = re.sub(
        r"\b(\d+)\s*(er|re|nde|nd|eme|ème|e)\b",
        lambda m: _ordinal_digits(int(m.group(1)), m.group(2).lower()),
        text,
        flags=re.IGNORECASE,
    )

    # Soustractions écrites avec des espaces : 12 - 5, x² - 5x.
    text = re.sub(r"\s+-\s+", " moins ", text)

    # Pourcentages et euros (avant les décimales).
    text = re.sub(r"\b(\d+(?:[.,]\d+)?)\s*%", lambda m: f"{_number(m.group(1))} pour cent", text)
    text = re.sub(r"\b(\d+(?:[.,]\d+)?)\s*€", lambda m: f"{_number(m.group(1))} euros", text)

    # Décimaux : 3,14.
    text = re.sub(
        r"\b(\d+),(\d+)\b",
        lambda m: f"{_int(int(m.group(1)))} virgule {_int(int(m.group(2)))}",
        text,
    )

    # Multiplication implicite : 3x -> trois x.
    text = re.sub(r"\b(\d+)([a-zA-Z])\b",
                  lambda m: f"{_int(int(m.group(1)))} {m.group(2)}", text)

    # Fractions littérales : AB/AC.
    text = re.sub(r"\b([A-Z]{1,3}|[a-z])\s*/\s*([A-Z]{1,3}|[a-z])\b",
                  lambda m: f"{m.group(1)} sur {m.group(2)}", text)

    # Abréviations courantes.
    text = re.sub(r"\bn\s*°\s*", "numéro ", text, flags=re.IGNORECASE)
    text = re.sub(r"\betc\.", "et cetera", text, flags=re.IGNORECASE)

    # Nombres restants.
    text = re.sub(r"\b\d+\b", lambda m: _int(int(m.group(0))), text)

    # Nettoyage des virgules et espaces.
    text = re.sub(r"\s*,\s*", ", ", text)
    text = re.sub(r"(?:,\s*){2,}", ", ", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"\(\s+", "(", text)
    text = re.sub(r"\s+\)", ")", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip(" ,"), refusals


def normalize(text: str, assume_square: bool = False) -> str:
    """Version courte, sans rapport de refus."""
    return normalize_report(text, assume_square)[0]
