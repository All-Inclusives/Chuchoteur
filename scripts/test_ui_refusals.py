"""Harnais de test : ouvre directement la vue 'Formules refusees'."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chuchoteur import config  # noqa: E402
from chuchoteur.app import ChuchoteurApp  # noqa: E402
from chuchoteur.ui import ChuchoteurUI  # noqa: E402

app = ChuchoteurApp(config.load_settings())
ui = ChuchoteurUI(app)
app.ui = ui
ui.show_view("refusals")
ui.run()
