"""Compare plusieurs strategies de copie apres un appui Ctrl+Alt."""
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
user32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, wintypes.WPARAM, wintypes.LPARAM]


class GUITHREADINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD),
        ("hwndActive", wintypes.HWND), ("hwndFocus", wintypes.HWND),
        ("hwndCapture", wintypes.HWND), ("hwndMenuOwner", wintypes.HWND),
        ("hwndMoveSize", wintypes.HWND), ("hwndCaret", wintypes.HWND),
        ("rcCaret", wintypes.RECT),
    ]


EXPECTED = "Le petit renard traverse la forêt en silence."
root = tk.Tk()
root.title("Test strategies copie")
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
    hwnd = user32.FindWindowW(None, "Test strategies copie")
    fg = user32.GetForegroundWindow()
    tid_fg = wintypes.DWORD()
    user32.GetWindowThreadProcessId(ctypes.c_void_p(fg), ctypes.byref(tid_fg))
    tid_cur = kernel32.GetCurrentThreadId()
    user32.AttachThreadInput(tid_cur, tid_fg.value, True)
    user32.SetForegroundWindow(ctypes.c_void_p(hwnd))
    user32.BringWindowToTop(ctypes.c_void_p(hwnd))
    user32.AttachThreadInput(tid_cur, tid_fg.value, False)


def wait_clip(prefix, timeout=1.2):
    end = time.time() + timeout
    while time.time() < end:
        val = selection.read_clipboard()
        if val.startswith(prefix):
            return val
        time.sleep(0.02)
    return selection.read_clipboard()


def chord_down():
    wininput.key_down(0x11)
    wininput.key_down(0x12)


def chord_up():
    wininput.key_up(0x12)
    wininput.key_up(0x11)


def wm_copy():
    fg = user32.GetForegroundWindow()
    tid = user32.GetWindowThreadProcessId(ctypes.c_void_p(fg), None)
    gti = GUITHREADINFO(cbSize=ctypes.sizeof(GUITHREADINFO))
    ok = user32.GetGUIThreadInfo(tid, ctypes.byref(gti))
    hwnd = gti.hwndFocus if ok else None
    if hwnd:
        user32.SendMessageW(ctypes.c_void_p(hwnd), 0x0301, 0, 0)  # WM_COPY
    return bool(hwnd)


def worker():
    time.sleep(1.0)
    force_foreground()
    time.sleep(0.3)

    # C : delai plus long apres relachement
    selection.write_clipboard("C")
    chord_down(); time.sleep(0.25); chord_up()
    time.sleep(0.45)
    wininput.ctrl_c()
    result["C"] = wait_clip("Le petit")

    # D : WM_COPY vers le controle focalise
    selection.write_clipboard("D")
    chord_down(); time.sleep(0.25); chord_up(); time.sleep(0.15)
    result["D_hwnd"] = wm_copy()
    result["D"] = wait_clip("Le petit")

    # E : double Ctrl+C
    selection.write_clipboard("E")
    chord_down(); time.sleep(0.25); chord_up(); time.sleep(0.15)
    wininput.ctrl_c(); time.sleep(0.08); wininput.ctrl_c()
    result["E"] = wait_clip("Le petit")

    root.after(0, root.destroy)


threading.Thread(target=worker, daemon=True).start()
root.mainloop()

for key in ("C", "D", "E"):
    val = result.get(key, "")
    print(f"{key}: {len(val)} caracteres | {val[:35]!r}")
print("D hwnd trouve:", result.get("D_hwnd"))
