"""Harnais de test : affiche l'onglet 'Derniere lecture' avec un exemple."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chuchoteur import config  # noqa: E402
from chuchoteur.app import ChuchoteurApp  # noqa: E402
from chuchoteur.ui import ChuchoteurUI  # noqa: E402

app = ChuchoteurApp(config.load_settings())
ui = ChuchoteurUI(app)
app.ui = ui
ui._handle({
    "kind": "lecture",
    "raw": "Théorème de Pythagore — Si un triangle ABC est rectangle en C, "
           "alors AB2 = AC2 + BC2.",
    "normalized": "Théorème de Pythagore, formule non prise en charge.",
    "refusals": [("AB2 = AC2 + BC2", "exposant perdu (AB2)")],
    "time": "16:12:04",
})
ui.show_view("reading")
ui.run()
