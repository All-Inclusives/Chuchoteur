"""Clique sur un onglet de la fenetre Chuchoteur via SendMessage (sans souris)."""
import ctypes
import time
from ctypes import wintypes

user32 = ctypes.windll.user32
user32.FindWindowW.restype = ctypes.c_void_p
user32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
user32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, wintypes.WPARAM, wintypes.LPARAM]

hwnd = user32.FindWindowW(None, "Chuchoteur")
print("hwnd:", hwnd)
x, y = 100, 231  # "Formules refusees" en coordonnees client
lparam = (y << 16) | x

user32.SendMessageW(ctypes.c_void_p(hwnd), 0x0200, 0, lparam)  # WM_MOUSEMOVE
time.sleep(0.05)
user32.SendMessageW(ctypes.c_void_p(hwnd), 0x0201, 1, lparam)  # WM_LBUTTONDOWN
time.sleep(0.05)
user32.SendMessageW(ctypes.c_void_p(hwnd), 0x0202, 0, lparam)  # WM_LBUTTONUP
print("clic envoye")
