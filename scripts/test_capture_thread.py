from pathlib import Path
import sys, threading, time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chuchoteur import selection

res = {}
t0 = time.time()
def worker():
    res["t"] = selection.get_selected_text(use_uia=False)

t = threading.Thread(target=worker)
t.start()
t.join(10)
print("termine:", not t.is_alive(), "| duree:", round(time.time() - t0, 2), "s")
print("texte:", repr(res.get("t", "<bloque>"))[:100])
