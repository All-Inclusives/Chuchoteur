import ctypes
u = ctypes.windll.user32
u.FindWindowW.restype = ctypes.c_void_p
u.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
hwnd = u.FindWindowW(None, "Chuchoteur")
print("hwnd:", hwnd)
if hwnd:
    r = ctypes.wintypes.RECT()
    u.GetWindowRect(ctypes.c_void_p(hwnd), ctypes.byref(r))
    print("rect:", r.left, r.top, r.right, r.bottom)
