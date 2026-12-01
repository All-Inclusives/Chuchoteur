import ctypes
from ctypes import wintypes
u = ctypes.WinDLL("user32", use_last_error=True)
u.RegisterHotKey.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_uint,ctypes.c_uint]
u.RegisterHotKey.restype=ctypes.c_bool
for name, mods, vk in [("ctrl+alt+f9",0x3,0x78),("ctrl+alt+p",0x3,0x50)]:
    ok = u.RegisterHotKey(None, 0x9999, mods, vk)
    print(name, "libre" if ok else f"PRIS (err {ctypes.get_last_error()})")
    if ok: u.UnregisterHotKey(None,0x9999)
