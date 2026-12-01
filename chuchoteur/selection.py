"""Récupération du texte sélectionné : UI Automation, puis presse-papier."""
from __future__ import annotations

import ctypes
import logging
import time

from . import wininput

log = logging.getLogger(__name__)

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# Signatures 64 bits : sans cela GlobalAlloc/GlobalLock tronquent les handles.
kernel32.GlobalAlloc.restype = ctypes.c_void_p
kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
kernel32.GlobalUnlock.restype = ctypes.c_int
kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
user32.OpenClipboard.argtypes = [ctypes.c_void_p]
user32.OpenClipboard.restype = ctypes.c_bool
user32.CloseClipboard.restype = ctypes.c_bool
user32.EmptyClipboard.restype = ctypes.c_bool
user32.GetClipboardData.restype = ctypes.c_void_p
user32.GetClipboardData.argtypes = [ctypes.c_uint]
user32.SetClipboardData.restype = ctypes.c_void_p
user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
user32.GetClipboardSequenceNumber.restype = ctypes.c_uint
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002

auto = None


def _load_uia():
    """Import paresseux : aucun bruit UIA/COM si l'option est desactivee."""
    global auto
    if auto is not None:
        return
    try:
        import uiautomation as _auto
        auto = _auto
    except Exception as exc:
        log.debug("uiautomation indisponible : %s", exc)
        auto = None


def _open_clipboard() -> bool:
    for _ in range(10):
        if user32.OpenClipboard(None):
            return True
        time.sleep(0.02)
    return False


def read_clipboard() -> str:
    if not _open_clipboard():
        return ""
    try:
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return ""
        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            return ""
        try:
            return ctypes.wstring_at(ptr)
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


def write_clipboard(text: str) -> bool:
    if not _open_clipboard():
        return False
    try:
        user32.EmptyClipboard()
        size = (len(text) + 1) * ctypes.sizeof(ctypes.c_wchar)
        handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, size)
        if not handle:
            return False
        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            return False
        try:
            ctypes.memmove(ptr, ctypes.create_unicode_buffer(text), size)
        finally:
            kernel32.GlobalUnlock(handle)
        return bool(user32.SetClipboardData(CF_UNICODETEXT, handle))
    finally:
        user32.CloseClipboard()


def _candidates(root):
    """Le contrôle focalisé, puis ses descendants sur deux niveaux."""
    yield root
    try:
        children = root.GetChildren()
    except Exception:
        return
    for child in children:
        yield child
        try:
            yield from child.GetChildren()
        except Exception:
            continue


def _selection_from(ctrl) -> str:
    try:
        pattern = ctrl.GetPattern(auto.PatternId.TextPattern)
    except Exception:
        return ""
    if not pattern:
        return ""
    try:
        ranges = pattern.GetSelection()
    except Exception:
        return ""
    parts = []
    for rng in ranges:
        try:
            parts.append(rng.GetText(-1))
        except Exception:
            continue
    return "".join(parts).strip()


def _uia_impl() -> str:
    try:
        focused = auto.GetFocusedControl()
    except Exception:
        return ""
    if focused is None:
        return ""
    for ctrl in _candidates(focused):
        text = _selection_from(ctrl)
        if text:
            return text
    return ""


def _uia_selection() -> str:
    _load_uia()
    if auto is None:
        return ""
    try:
        initializer = getattr(auto, "UIAutomationInitializerInThread", None)
        if initializer is not None:
            with initializer():
                return _uia_impl()
        return _uia_impl()
    except Exception as exc:
        # COM indisponible dans ce fil, UIA absent, application sans accessibilite...
        log.debug("UI Automation indisponible : %s", exc)
        return ""


def _send_ctrl_c() -> None:
    # Relâche Alt (le raccourci peut être encore enfoncé) avant Ctrl+C.
    wininput.ctrl_c()


def _wait_modifiers_released(timeout: float = 1.5) -> bool:
    """Attend que Ctrl/Alt/Maj/Win soient relâchés.

    Sans cela, le Ctrl+C injecté pendant que l'utilisateur tient encore Alt
    devient Alt+C et la copie échoue.
    """
    keys = (0x11, 0x12, 0x10, 0x5B, 0x5C)  # Ctrl, Alt, Maj, Win gauche/droite
    deadline = time.time() + timeout
    while time.time() < deadline:
        if not any(user32.GetAsyncKeyState(vk) & 0x8000 for vk in keys):
            return True
        time.sleep(0.01)
    return False


def _clipboard_selection() -> str:
    if not _wait_modifiers_released():
        log.warning("Modificateurs toujours enfoncés, la copie peut échouer")
    time.sleep(0.15)  # laisse l'application cible traiter les relâchements
    before = read_clipboard()
    seq0 = user32.GetClipboardSequenceNumber()
    _send_ctrl_c()
    time.sleep(0.12)
    _send_ctrl_c()
    text = ""
    deadline = time.time() + 1.5
    while time.time() < deadline:
        text = read_clipboard()
        if user32.GetClipboardSequenceNumber() != seq0 and text.strip():
            break
        time.sleep(0.03)
    copied = user32.GetClipboardSequenceNumber() != seq0 and bool(text.strip())
    if copied and text != before:
        write_clipboard(before)
    result = text.strip() if copied else ""
    log.info("Capture presse-papier : %d caractères", len(result))
    return result


def get_selected_text(use_uia: bool = False) -> str:
    if use_uia:
        text = _uia_selection()
        if text:
            return text
    try:
        return _clipboard_selection()
    except Exception as exc:
        log.warning("Capture de sélection impossible : %s", exc)
        return ""
