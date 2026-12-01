"""Raccourci clavier global via RegisterHotKey (pas de hook bas niveau)."""
from __future__ import annotations

import ctypes
import logging
import threading
from ctypes import wintypes

log = logging.getLogger(__name__)

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.RegisterHotKey.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_uint, ctypes.c_uint]
user32.RegisterHotKey.restype = ctypes.c_bool
user32.UnregisterHotKey.argtypes = [ctypes.c_void_p, ctypes.c_int]
user32.UnregisterHotKey.restype = ctypes.c_bool
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint]
user32.GetMessageW.restype = ctypes.c_int

WM_HOTKEY = 0x0312
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008

_MODS = {"ctrl": MOD_CONTROL, "control": MOD_CONTROL, "alt": MOD_ALT,
         "shift": MOD_SHIFT, "win": MOD_WIN}


def _vk(name: str) -> int | None:
    name = name.strip().lower()
    if len(name) == 1 and name.isalnum():
        return ord(name.upper())
    if name.startswith("f") and name[1:].isdigit():
        n = int(name[1:])
        if 1 <= n <= 24:
            return 0x70 + n - 1
    special = {"space": 0x20, "tab": 0x09, "esc": 0x1B, "escape": 0x1B,
               "enter": 0x0D, "left": 0x25, "right": 0x27, "up": 0x26, "down": 0x28}
    return special.get(name)


class Hotkey(threading.Thread):
    def __init__(self, spec: str, callback):
        super().__init__(daemon=True, name="hotkey")
        self.spec = spec
        self.callback = callback
        self.ok = False
        self.error = ""
        self.ready = threading.Event()
        self._id = 0x5C11

    def run(self) -> None:
        try:
            mods = 0
            keys: list[str] = []
            for part in self.spec.lower().split("+"):
                part = part.strip()
                if part in _MODS:
                    mods |= _MODS[part]
                elif part:
                    keys.append(part)
            if len(keys) != 1:
                self.error = f"Raccourci invalide : {self.spec!r}"
                log.error(self.error)
                self.ready.set()
                return
            vk = _vk(keys[0])
            if vk is None:
                self.error = f"Touche inconnue : {keys[0]!r}"
                log.error(self.error)
                self.ready.set()
                return
            log.info("Raccourci : enregistrement de %s (mods=0x%X, vk=0x%X)", self.spec, mods, vk)
            if not user32.RegisterHotKey(None, self._id, mods, vk):
                err = ctypes.get_last_error()
                self.error = (f"Impossible d'enregistrer {self.spec} "
                              f"(erreur {err}) - deja utilise ?")
                log.error(self.error)
                self.ready.set()
                return
            self.ok = True
            self.ready.set()
            log.info("Raccourci %s enregistre (id=0x%X)", self.spec, self._id)
            msg = wintypes.MSG()
            while True:
                ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if ret == 0:
                    log.info("Raccourci : boucle terminee (WM_QUIT)")
                    break
                if ret == -1:
                    log.error("Raccourci : GetMessage a echoue (err %s)", ctypes.get_last_error())
                    break
                if msg.message == WM_HOTKEY and msg.wParam == self._id:
                    log.info("Raccourci declenche")
                    threading.Thread(target=self.callback, daemon=True).start()
        except Exception:
            log.exception("Raccourci : exception dans le fil")
            self.ready.set()
        finally:
            if self.ok:
                user32.UnregisterHotKey(None, self._id)
                log.info("Raccourci desenregistre")
