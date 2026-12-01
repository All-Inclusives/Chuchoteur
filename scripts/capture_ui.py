"""Capture la fenetre Chuchoteur via PrintWindow (sans capturer l'ecran)."""
from pathlib import Path
import ctypes
from ctypes import wintypes

from PIL import Image

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

user32.FindWindowW.restype = ctypes.c_void_p
user32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
gdi32.CreateCompatibleDC.restype = ctypes.c_void_p
gdi32.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
gdi32.CreateCompatibleBitmap.restype = ctypes.c_void_p
gdi32.CreateCompatibleBitmap.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
gdi32.SelectObject.restype = ctypes.c_void_p
gdi32.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
user32.GetWindowDC.restype = ctypes.c_void_p
user32.GetWindowDC.argtypes = [ctypes.c_void_p]
user32.PrintWindow.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
user32.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.RECT)]

hwnd = user32.FindWindowW(None, "Chuchoteur")
print("hwnd:", hwnd)
if not hwnd:
    raise SystemExit(1)

rect = wintypes.RECT()
user32.GetWindowRect(ctypes.c_void_p(hwnd), ctypes.byref(rect))
w = rect.right - rect.left
h = rect.bottom - rect.top
print("taille:", w, h)


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD), ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


hwnd_dc = user32.GetWindowDC(ctypes.c_void_p(hwnd))
mem_dc = gdi32.CreateCompatibleDC(ctypes.c_void_p(hwnd_dc))
bmp = gdi32.CreateCompatibleBitmap(ctypes.c_void_p(hwnd_dc), w, h)
gdi32.SelectObject(ctypes.c_void_p(mem_dc), ctypes.c_void_p(bmp))
ok = user32.PrintWindow(ctypes.c_void_p(hwnd), ctypes.c_void_p(mem_dc), 2)
print("PrintWindow:", ok)

bi = BITMAPINFO()
bi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
bi.bmiHeader.biWidth = w
bi.bmiHeader.biHeight = -h
bi.bmiHeader.biPlanes = 1
bi.bmiHeader.biBitCount = 32
bi.bmiHeader.biCompression = 0

buf = ctypes.create_string_buffer(w * h * 4)
gdi32.GetDIBits(ctypes.c_void_p(mem_dc), ctypes.c_void_p(bmp), 0, h, buf,
                ctypes.byref(bi), 0)

img = Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1)
out = str(Path(__file__).resolve().parents[1] / "samples" / "ui.png")
img.save(out)
print("saved", out)

gdi32.DeleteObject(ctypes.c_void_p(bmp))
gdi32.DeleteDC(ctypes.c_void_p(mem_dc))
user32.ReleaseDC(ctypes.c_void_p(hwnd), ctypes.c_void_p(hwnd_dc))
