"""Diagnostic bas niveau : bureau d'entree, fenetre active, injection SendInput."""
import ctypes
import threading
import time
from ctypes import wintypes

user32 = ctypes.windll.user32

user32.GetForegroundWindow.restype = ctypes.c_void_p
hwnd = user32.GetForegroundWindow()
buf = ctypes.create_unicode_buffer(256)
user32.GetWindowTextW(ctypes.c_void_p(hwnd), buf, 256)
print("fenetre active:", repr(buf.value))

user32.OpenInputDesktop.restype = ctypes.c_void_p
desk = user32.OpenInputDesktop(0, False, 0x0100)
print("OpenInputDesktop:", hex(desk) if desk else "ECHEC (session verrouillee ?)")

ULONG_PTR = ctypes.c_ulonglong if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_ulong


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD), ("wParamH", wintypes.WORD)]


class _U(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


print("sizeof(INPUT) =", ctypes.sizeof(INPUT))


def send(vk, up=False):
    inp = INPUT(type=1)
    inp.u.ki = KEYBDINPUT(wVk=vk, wScan=0, dwFlags=2 if up else 0, time=0, dwExtraInfo=0)
    n = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    return n


MOD_ALT, MOD_CONTROL = 0x1, 0x2
WM_HOTKEY = 0x0312
ok = user32.RegisterHotKey(None, 0x2222, MOD_CONTROL | MOD_ALT, 0x78)
print("RegisterHotKey:", bool(ok), "err:", ctypes.get_last_error())


def sender():
    time.sleep(1.0)
    for vk, up in [(0x11, 0), (0x12, 0), (0x78, 0), (0x78, 1), (0x12, 1), (0x11, 1)]:
        n = send(vk, up)
        print("  SendInput", hex(vk), "up" if up else "down", "->", n, "err", ctypes.get_last_error())
        time.sleep(0.05)


threading.Thread(target=sender, daemon=True).start()
msg = wintypes.MSG()
triggered = False
deadline = time.time() + 4
while time.time() < deadline:
    if user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
        if msg.message == WM_HOTKEY:
            triggered = True
            print("WM_HOTKEY recu")
            break
    time.sleep(0.02)
print("SendInput declenche le raccourci:", triggered)
user32.UnregisterHotKey(None, 0x2222)
