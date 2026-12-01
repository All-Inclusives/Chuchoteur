"""Auto-test du mecanisme RegisterHotKey avec injection de touches."""
import ctypes
import threading
import time
from ctypes import wintypes

user32 = ctypes.windll.user32
MOD_ALT, MOD_CONTROL = 0x1, 0x2
WM_HOTKEY = 0x0312
VK_CONTROL, VK_MENU, VK_F9, KEYUP = 0x11, 0x12, 0x78, 0x0002

ok = user32.RegisterHotKey(None, 0x1234, MOD_CONTROL | MOD_ALT, VK_F9)
print("enregistre:", bool(ok), "err:", ctypes.get_last_error())


def sender():
    time.sleep(1.0)
    for vk, up in [(VK_CONTROL, 0), (VK_MENU, 0), (VK_F9, 0),
                   (VK_F9, 1), (VK_MENU, 1), (VK_CONTROL, 1)]:
        user32.keybd_event(vk, 0, KEYUP if up else 0, 0)
        time.sleep(0.03)


threading.Thread(target=sender, daemon=True).start()

msg = wintypes.MSG()
triggered = False
deadline = time.time() + 5
while time.time() < deadline:
    if user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
        if msg.message == WM_HOTKEY:
            print("WM_HOTKEY recu, id =", msg.wParam)
            triggered = True
            break
    time.sleep(0.02)

print("declenche:", triggered)
user32.UnregisterHotKey(None, 0x1234)
