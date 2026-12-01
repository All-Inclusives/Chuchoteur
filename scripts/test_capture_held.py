"""Scenario reel : fenetre au premier plan + Ctrl+Alt maintenus pendant la capture."""
import ctypes
import sys
from pathlib import Path
import threading
import time
import tkinter as tk
from ctypes import wintypes

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chuchoteur import selection, wininput  # noqa: E402

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
user32.FindWindowW.restype = ctypes.c_void_p
user32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
user32.GetForegroundWindow.restype = ctypes.c_void_p
user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD)]
user32.SetForegroundWindow.argtypes = [ctypes.c_void_p]
user32.BringWindowToTop.argtypes = [ctypes.c_void_p]
user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]

EXPECTED = "Le petit renard traverse la forêt en silence."

root = tk.Tk()
root.title("Test capture maintenue")
root.geometry("720x220+180+180")
root.attributes("-topmost", True)
txt = tk.Text(root, font=("Segoe UI", 15), wrap="word", padx=12, pady=12)
txt.pack(fill="both", expand=True)
txt.insert("1.0", EXPECTED)
txt.tag_add("sel", "1.0", "end-1c")
txt.tag_config("sel", background="#bcd7ff")
txt.focus_force()
root.update()


def force_foreground():
    hwnd = user32.FindWindowW(None, "Test capture maintenue")
    fg = user32.GetForegroundWindow()
    tid_fg = wintypes.DWORD()
    user32.GetWindowThreadProcessId(ctypes.c_void_p(fg), ctypes.byref(tid_fg))
    tid_cur = kernel32.GetCurrentThreadId()
    user32.AttachThreadInput(tid_cur, tid_fg.value, True)
    user32.SetForegroundWindow(ctypes.c_void_p(hwnd))
    user32.BringWindowToTop(ctypes.c_void_p(hwnd))
    user32.AttachThreadInput(tid_cur, tid_fg.value, False)


result = {}


def worker():
    time.sleep(1.0)
    force_foreground()
    time.sleep(0.3)
    # L'utilisateur maintient Ctrl+Alt comme pour le raccourci.
    wininput.key_down(0x11)
    wininput.key_down(0x12)

    def release():
        time.sleep(0.3)
        wininput.key_up(0x12)
        wininput.key_up(0x11)

    threading.Thread(target=release, daemon=True).start()
    t0 = time.time()
    result["text"] = selection.get_selected_text(use_uia=False)
    result["duree"] = time.time() - t0
    root.after(0, root.destroy)


threading.Thread(target=worker, daemon=True).start()
root.mainloop()

got = result.get("text", "")
print("capture:", len(got), "caracteres en", f"{result.get('duree', 0):.2f}s")
print("correcte:", got.strip() == EXPECTED)
print("debut:", repr(got[:60]))
