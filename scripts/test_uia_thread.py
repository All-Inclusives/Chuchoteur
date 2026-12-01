import sys, threading
sys.path.insert(0, r"P:\U_Read_It_2_Me")
from chuchoteur import selection

res = {}
def worker():
    res["text"] = selection._uia_selection()

t = threading.Thread(target=worker)
t.start(); t.join()
print("resultat UIA dans un fil:", repr(res.get("text"))[:100])
print("pas d'erreur COM")
