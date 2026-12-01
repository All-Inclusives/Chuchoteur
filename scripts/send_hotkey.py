"""Met la fenetre de test au premier plan puis simule Ctrl+Alt+F9."""
import ctypes
import time

user32 = ctypes.windll.user32
user32.FindWindowW.restype = ctypes.c_void_p
user32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
user32.SetForegroundWindow.argtypes = [ctypes.c_void_p]
user32.SetForegroundWindow.restype = ctypes.c_bool

hwnd = user32.FindWindowW(None, "Test Chuchoteur")
print("fenetre trouvee:", bool(hwnd))
if hwnd:
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.6)

VK_CONTROL, VK_MENU, VK_F9, KEYUP = 0x11, 0x12, 0x78, 0x0002


def key(vk, up=False):
    user32.keybd_event(vk, 0, KEYUP if up else 0, 0)


print("envoi Ctrl+Alt+F9")
key(VK_CONTROL)
key(VK_MENU)
key(VK_F9)
key(VK_F9, True)
key(VK_MENU, True)
key(VK_CONTROL, True)
