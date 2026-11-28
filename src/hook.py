"""Low-level Windows mouse hook (WH_MOUSE_LL) for intercepting wheel events."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import threading
from typing import Callable

from smoother import MAGIC_EXTRA_INFO

WH_MOUSE_LL = 14
WM_MOUSEWHEEL = 0x020A
WM_MOUSEHWHEEL = 0x020E
WM_QUIT = 0x0012


class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", wintypes.POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


HOOKPROC = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM
)

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

_user32.SetWindowsHookExW.argtypes = [
    ctypes.c_int,
    HOOKPROC,
    wintypes.HINSTANCE,
    wintypes.DWORD,
]
_user32.SetWindowsHookExW.restype = wintypes.HHOOK

_user32.CallNextHookEx.argtypes = [
    wintypes.HHOOK,
    ctypes.c_int,
    wintypes.WPARAM,
    wintypes.LPARAM,
]
_user32.CallNextHookEx.restype = ctypes.c_ssize_t

_user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
_user32.UnhookWindowsHookEx.restype = wintypes.BOOL

_user32.GetMessageW.argtypes = [
    ctypes.POINTER(wintypes.MSG),
    wintypes.HWND,
    wintypes.UINT,
    wintypes.UINT,
]
_user32.GetMessageW.restype = wintypes.BOOL

_user32.PostThreadMessageW.argtypes = [
    wintypes.DWORD,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM,
]
_user32.PostThreadMessageW.restype = wintypes.BOOL


class MouseWheelHook:
    """Installs WH_MOUSE_LL on a dedicated thread and forwards wheel deltas."""

    def __init__(self, on_wheel: Callable[[int, bool], None]) -> None:
        self._on_wheel = on_wheel
        self.enabled = True
        self._hook: wintypes.HHOOK | None = None
        self._thread_id: int | None = None
        self._ready = threading.Event()
        self._thread = threading.Thread(target=self._run, name="mouse_hook", daemon=True)
        # Keep callback reference alive for the lifetime of the hook.
        self._proc = HOOKPROC(self._callback)

    def start(self) -> None:
        self._thread.start()
        self._ready.wait(timeout=2.0)

    def stop(self) -> None:
        if self._thread_id is not None:
            _user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)
        self._thread.join(timeout=2.0)

    def _callback(self, n_code: int, w_param: int, l_param: int) -> int:
        if n_code >= 0 and self.enabled and w_param in (WM_MOUSEWHEEL, WM_MOUSEHWHEEL):
            info = ctypes.cast(l_param, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
            if info.dwExtraInfo != MAGIC_EXTRA_INFO:
                delta = ctypes.c_int16((info.mouseData >> 16) & 0xFFFF).value
                if delta != 0:
                    self._on_wheel(delta, w_param == WM_MOUSEHWHEEL)
                    return 1
        return _user32.CallNextHookEx(self._hook, n_code, w_param, l_param)

    def _run(self) -> None:
        self._thread_id = _kernel32.GetCurrentThreadId()
        self._hook = _user32.SetWindowsHookExW(WH_MOUSE_LL, self._proc, None, 0)
        self._ready.set()
        if not self._hook:
            return
        try:
            msg = wintypes.MSG()
            while _user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                _user32.TranslateMessage(ctypes.byref(msg))
                _user32.DispatchMessageW(ctypes.byref(msg))
        finally:
            _user32.UnhookWindowsHookEx(self._hook)
            self._hook = None
