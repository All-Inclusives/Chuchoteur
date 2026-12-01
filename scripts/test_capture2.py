import sys, time
sys.path.insert(0, r"P:\U_Read_It_2_Me")
from chuchoteur import selection

t0 = time.time()
print("modificateurs relaches:", selection._wait_modifiers_released(), f"({time.time()-t0:.3f}s)")
t0 = time.time()
texte = selection.get_selected_text(use_uia=False)
print("capture:", len(texte), "caracteres en", f"{time.time()-t0:.2f}s")
