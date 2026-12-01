"""Diagnostic : session, presse-papier (egalite exacte), raccourcis disponibles."""
import ctypes
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chuchoteur import selection  # noqa: E402

print("session id:", ctypes.windll.kernel32.WTSGetActiveConsoleSessionId())
print("process session:", os.environ.get("SESSIONNAME", "?"))
print("pid session:", __import__("subprocess").run(
    ["powershell", "-NoProfile", "-Command", "(Get-Process -Id $PID).SessionId"],
    capture_output=True, text=True).stdout.strip())

sample = "Test Chuchoteur : \u00c9\u00e0\u00e7\u00f9, 42 %"
selection.write_clipboard(sample)
back = selection.read_clipboard()
print("clipboard equal:", back == sample, "| len:", len(back))

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.RegisterHotKey.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_uint, ctypes.c_uint]
user32.RegisterHotKey.restype = ctypes.c_bool
user32.UnregisterHotKey.argtypes = [ctypes.c_void_p, ctypes.c_int]
user32.UnregisterHotKey.restype = ctypes.c_bool

MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN = 0x1, 0x2, 0x4, 0x8
combos = [
    ("ctrl+alt+r", MOD_CONTROL | MOD_ALT, 0x52),
    ("ctrl+alt+p", MOD_CONTROL | MOD_ALT, 0x50),
    ("ctrl+alt+f9", MOD_CONTROL | MOD_ALT, 0x78),
    ("ctrl+shift+f9", MOD_CONTROL | MOD_SHIFT, 0x78),
    ("ctrl+alt+f10", MOD_CONTROL | MOD_ALT, 0x79),
]
for name, mods, vk in combos:
    ok = user32.RegisterHotKey(None, 0x7777, mods, vk)
    err = ctypes.get_last_error()
    print(f"{name:16} -> {bool(ok)}  err={err}")
    if ok:
        user32.UnregisterHotKey(None, 0x7777)
