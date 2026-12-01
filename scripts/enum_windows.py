"""Liste les fenetres d'un processus (pour verifier l'icone pystray)."""
import ctypes
import sys
from ctypes import wintypes

user32 = ctypes.windll.user32
pid = int(sys.argv[1])

WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]

found = []


def callback(hwnd, lparam):
    proc = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(proc))
    if proc.value == pid:
        cls = ctypes.create_unicode_buffer(256)
        title = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, cls, 256)
        user32.GetWindowTextW(hwnd, title, 256)
        found.append((hwnd, cls.value, title.value, bool(user32.IsWindowVisible(hwnd))))
    return True


user32.EnumWindows(WNDENUMPROC(callback), 0)
for item in found:
    print(item)
print("total:", len(found))
