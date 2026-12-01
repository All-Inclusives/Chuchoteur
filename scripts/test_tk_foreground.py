"""Force le premier plan sur une fenetre Tk puis teste la copie de selection."""
import ctypes
import sys
from pathlib import Path
import threading
import time
import tkinter as tk
from ctypes import wintypes

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chuchoteur import selection  # noqa: E402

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
root.title("Test Tk premier plan")
root.geometry("720x220+180+180")
root.attributes("-topmost", True)
txt = tk.Text(root, font=("Segoe UI", 15), wrap="word", padx=12, pady=12)
txt.pack(fill="both", expand=True)
txt.insert("1.0", EXPECTED)
txt.tag_add("sel", "1.0", "end-1c")
txt.tag_config("sel", background="#bcd7ff")
txt.focus_force()
root.update()

result = {}


def force_foreground():
    hwnd = user32.FindWindowW(None, "Test Tk premier plan")
    fg = user32.GetForegroundWindow()
    tid_fg = wintypes.DWORD()
    user32.GetWindowThreadProcessId(ctypes.c_void_p(fg), ctypes.byref(tid_fg))
    tid_cur = kernel32.GetCurrentThreadId()
    user32.AttachThreadInput(tid_cur, tid_fg.value, True)
    user32.SetForegroundWindow(ctypes.c_void_p(hwnd))
    user32.BringWindowToTop(ctypes.c_void_p(hwnd))
    user32.AttachThreadInput(tid_cur, tid_fg.value, False)


def worker():
    time.sleep(1.0)
    force_foreground()
    time.sleep(0.3)
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(ctypes.c_void_p(user32.GetForegroundWindow()), buf, 256)
    result["fg"] = buf.value
    result["text"] = selection._clipboard_selection()
    root.after(0, root.destroy)


threading.Thread(target=worker, daemon=True).start()
root.mainloop()

got = result.get("text", "")
print("fenetre au premier plan:", repr(result.get("fg")))
print("capture:", len(got), "caracteres | correcte:", got.strip() == EXPECTED)
print("debut:", repr(got[:60]))
