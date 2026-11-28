"""Scroll smoothing accumulator and Win32 SendInput wheel injector."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import math
import queue
import threading
import time

MAGIC_EXTRA_INFO = 0x534D5448  # "SMTH" - identifies our synthetic wheel events
INPUT_MOUSE = 0
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_HWHEEL = 0x1000


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", wintypes.DWORD),
        ("union", _INPUT_UNION),
    ]


_user32 = ctypes.WinDLL("user32", use_last_error=True)
_winmm = ctypes.WinDLL("winmm", use_last_error=True)
_user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
_user32.SendInput.restype = wintypes.UINT


def send_wheel(delta: int, horizontal: bool = False) -> None:
    """Inject a synthetic mouse wheel delta tagged with MAGIC_EXTRA_INFO."""
    if delta == 0:
        return
    flags = MOUSEEVENTF_HWHEEL if horizontal else MOUSEEVENTF_WHEEL
    inp = INPUT(
        type=INPUT_MOUSE,
        union=_INPUT_UNION(
            mi=MOUSEINPUT(
                dx=0,
                dy=0,
                mouseData=wintypes.DWORD(delta & 0xFFFFFFFF),
                dwFlags=flags,
                time=0,
                dwExtraInfo=MAGIC_EXTRA_INFO,
            )
        ),
    )
    _user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


class ScrollAxis:
    """Exponential scroll smoother for a single axis with exact delta conservation."""

    def __init__(self) -> None:
        self.remaining: float = 0.0
        self.carry: float = 0.0

    def add(self, delta: float) -> None:
        self.remaining += delta

    def is_idle(self) -> bool:
        return abs(self.remaining) < 1e-6 and abs(self.carry) < 1e-6

    def step(self, dt: float, smoothness: float) -> int:
        """Advance by dt seconds and return the integer wheel delta to inject."""
        if self.is_idle():
            return 0
        if abs(self.remaining) < 0.25:
            emit = int(round(self.remaining + self.carry))
            self.remaining = 0.0
            self.carry = 0.0
            return emit

        alpha = 1.0 - math.exp(-dt / max(smoothness, 0.001))
        move = self.remaining * alpha
        self.remaining -= move
        self.carry += move
        emit = int(self.carry)  # Truncates toward zero
        self.carry -= emit
        return emit

    def reset(self) -> None:
        self.remaining = 0.0
        self.carry = 0.0


class SmootherWorker:
    """Background worker that drains wheel events and emits smooth SendInput steps."""

    def __init__(
        self,
        smoothness: float = 0.065,
        step_multiplier: float = 1.0,
        hz: int = 120,
        injector=send_wheel,
    ) -> None:
        self.smoothness = smoothness
        self.step_multiplier = step_multiplier
        self.interval = 1.0 / max(hz, 30)
        self._injector = injector
        self._queue: queue.SimpleQueue[tuple[bool, int] | None] = queue.SimpleQueue()
        self._stop_event = threading.Event()
        self._vertical = ScrollAxis()
        self._horizontal = ScrollAxis()
        self._thread = threading.Thread(target=self._run, name="smoother", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def push(self, delta: int, horizontal: bool = False) -> None:
        self._queue.put((horizontal, delta))

    def clear(self) -> None:
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
        self._vertical.reset()
        self._horizontal.reset()

    def stop(self) -> None:
        self._stop_event.set()
        self._queue.put(None)
        self._thread.join(timeout=2.0)

    def _drain_queue(self, block: bool) -> bool:
        """Drain pending wheel deltas; returns False if stop sentinel received."""
        if block:
            item = self._queue.get()
            if item is None:
                return False
            horiz, delta = item
            (self._horizontal if horiz else self._vertical).add(delta * self.step_multiplier)
        while not self._queue.empty():
            item = self._queue.get_nowait()
            if item is None:
                return False
            horiz, delta = item
            (self._horizontal if horiz else self._vertical).add(delta * self.step_multiplier)
        return True

    def _run(self) -> None:
        timer_active = False
        last_tick = time.perf_counter()
        try:
            while not self._stop_event.is_set():
                idle = self._vertical.is_idle() and self._horizontal.is_idle()
                if idle:
                    if timer_active:
                        _winmm.timeEndPeriod(1)
                        timer_active = False
                    if not self._drain_queue(block=True):
                        break
                    last_tick = time.perf_counter()
                    continue

                if not timer_active:
                    _winmm.timeBeginPeriod(1)
                    timer_active = True

                if not self._drain_queue(block=False):
                    break

                now = time.perf_counter()
                dt = min(max(now - last_tick, 0.001), 0.05)
                last_tick = now

                v_emit = self._vertical.step(dt, self.smoothness)
                h_emit = self._horizontal.step(dt, self.smoothness)
                if v_emit:
                    self._injector(v_emit, False)
                if h_emit:
                    self._injector(h_emit, True)

                time.sleep(self.interval)
        finally:
            if timer_active:
                _winmm.timeEndPeriod(1)
