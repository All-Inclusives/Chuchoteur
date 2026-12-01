"""Harnais de test : ouvre directement la vue 'Formules refusees'."""
import sys

sys.path.insert(0, r"P:\U_Read_It_2_Me")

from chuchoteur import config  # noqa: E402
from chuchoteur.app import ChuchoteurApp  # noqa: E402
from chuchoteur.ui import ChuchoteurUI  # noqa: E402

app = ChuchoteurApp(config.load_settings())
ui = ChuchoteurUI(app)
app.ui = ui
ui.show_view("refusals")
ui.run()
