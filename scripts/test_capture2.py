from pathlib import Path
import sys, time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chuchoteur import selection

t0 = time.time()
print("modificateurs relaches:", selection._wait_modifiers_released(), f"({time.time()-t0:.3f}s)")
t0 = time.time()
texte = selection.get_selected_text(use_uia=False)
print("capture:", len(texte), "caracteres en", f"{time.time()-t0:.2f}s")
