"""A/B : copie directe vs copie apres simulation de Ctrl+Alt maintenus."""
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
root.title("Test AB copie")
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
    hwnd = user32.FindWindowW(None, "Test AB copie")
    fg = user32.GetForegroundWindow()
    tid_fg = wintypes.DWORD()
    user32.GetWindowThreadProcessId(ctypes.c_void_p(fg), ctypes.byref(tid_fg))
    tid_cur = kernel32.GetCurrentThreadId()
    user32.AttachThreadInput(tid_cur, tid_fg.value, True)
    user32.SetForegroundWindow(ctypes.c_void_p(hwnd))
    user32.BringWindowToTop(ctypes.c_void_p(hwnd))
    user32.AttachThreadInput(tid_cur, tid_fg.value, False)


def wait_clip(expected_prefix, timeout=1.2):
    end = time.time() + timeout
    while time.time() < end:
        val = selection.read_clipboard()
        if val.startswith(expected_prefix):
            return val
        time.sleep(0.02)
    return selection.read_clipboard()


def worker():
    time.sleep(1.0)
    force_foreground()
    time.sleep(0.3)
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(ctypes.c_void_p(user32.GetForegroundWindow()), buf, 256)
    result["fg"] = buf.value

    selection.write_clipboard("AVANT")
    wininput.ctrl_c()
    result["A"] = wait_clip("Le petit")

    selection.write_clipboard("AVANT2")
    wininput.key_down(0x11)
    wininput.key_down(0x12)
    time.sleep(0.25)
    wininput.key_up(0x12)
    wininput.key_up(0x11)
    time.sleep(0.05)
    wininput.ctrl_c()
    result["B"] = wait_clip("Le petit")

    result["down_state"] = {
        vk: bool(user32.GetAsyncKeyState(vk) & 0x8000) for vk in (0x11, 0x12)
    }
    root.after(0, root.destroy)


threading.Thread(target=worker, daemon=True).start()
root.mainloop()

print("premier plan:", repr(result.get("fg")))
print("A (Ctrl+C direct):", len(result.get("A", "")), repr(result.get("A", "")[:40]))
print("B (apres Ctrl+Alt simules):", len(result.get("B", "")), repr(result.get("B", "")[:40]))
print("etat touches:", result.get("down_state"))
