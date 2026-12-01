import sys, threading, time
sys.path.insert(0, r"P:\U_Read_It_2_Me")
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
