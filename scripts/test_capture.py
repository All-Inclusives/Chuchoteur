"""Test : capture du texte d'une vraie fenetre Tk via get_selected_text()."""
import ctypes
import sys
from pathlib import Path
import threading
import time
import tkinter as tk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chuchoteur import selection  # noqa: E402

user32 = ctypes.windll.user32
user32.FindWindowW.restype = ctypes.c_void_p
user32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
user32.SetForegroundWindow.argtypes = [ctypes.c_void_p]
user32.GetForegroundWindow.restype = ctypes.c_void_p

EXPECTED = "Le petit renard traverse la forêt en silence. Il cherche un endroit chaud pour dormir."

root = tk.Tk()
root.title("Capture Chuchoteur")
root.geometry("760x300+140+140")
root.attributes("-topmost", True)
txt = tk.Text(root, font=("Segoe UI", 16), wrap="word", padx=14, pady=14)
txt.pack(fill="both", expand=True)
txt.insert("1.0", EXPECTED)
txt.tag_add("sel", "1.0", "end-1c")
txt.tag_configure("sel", background="#bcd7ff")
txt.focus_force()
root.update()

result = {}


def worker():
    time.sleep(1.2)
    hwnd = user32.FindWindowW(None, "Capture Chuchoteur")
    user32.ShowWindow(ctypes.c_void_p(hwnd), 9)
    user32.SetForegroundWindow(ctypes.c_void_p(hwnd))
    txt.focus_force()
    time.sleep(0.6)
    fg = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(ctypes.c_void_p(user32.GetForegroundWindow()), fg, 256)
    result["fg"] = fg.value
    result["text"] = selection.get_selected_text()
    root.after(0, root.destroy)


threading.Thread(target=worker, daemon=True).start()
root.mainloop()

got = result.get("text", "")
print("fenetre active au moment du test:", repr(result.get("fg")))
print("capture ok:", bool(got), "| longueur:", len(got))
print("correspond au texte attendu:", got.strip() == EXPECTED)
print("debut:", repr(got[:80]))
