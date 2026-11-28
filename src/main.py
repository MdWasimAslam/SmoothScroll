"""Entry point: single-instance guard, config, startup registry, GUI, and tray."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import sys
import winreg

from PIL import Image, ImageDraw
import pystray

from hook import MouseWheelHook
from smoother import SmootherWorker
from ui import SmoothScrollWindow

APP_NAME = "SmoothScroll"
ERROR_ALREADY_EXISTS = 183
MUTEX_NAME = "Global\\SmoothScrollOpenSourceMutex"
RUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
DEFAULTS = {"smoothness": 0.065, "step_multiplier": 1.0, "hz": 120, "theme": "dark"}


def enable_dpi_awareness() -> None:
    try:
        ctypes.WinDLL("shcore").SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.WinDLL("shcore").SetProcessDpiAwareness(1)
        except Exception:
            pass


def resource_path(relative: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / relative


def config_path() -> Path:
    exe_dir = (
        Path(sys.executable).resolve().parent
        if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent.parent
    )
    if "--portable" in sys.argv[1:] or (exe_dir / "portable.txt").exists():
        return exe_dir / "config.json"
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / APP_NAME / "config.json"
    return exe_dir / "config.json"


def load_config() -> dict:
    cfg_file = config_path()
    if not cfg_file.exists():
        return dict(DEFAULTS)
    try:
        data = json.loads(cfg_file.read_text(encoding="utf-8"))
        return {
            "smoothness": float(data.get("smoothness", DEFAULTS["smoothness"])),
            "step_multiplier": float(
                data.get("step_multiplier", DEFAULTS["step_multiplier"])
            ),
            "hz": int(data.get("hz", DEFAULTS["hz"])),
            "theme": str(data.get("theme", DEFAULTS["theme"])),
        }
    except (OSError, ValueError, TypeError):
        return dict(DEFAULTS)


def save_config(cfg: dict) -> None:
    try:
        cfg_file = config_path()
        cfg_file.parent.mkdir(parents=True, exist_ok=True)
        cfg_file.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    except OSError:
        pass


def startup_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{Path(sys.executable).resolve()}" --minimized'
    script = Path(__file__).resolve()
    return f'"{Path(sys.executable).resolve()}" "{script}" --minimized'


def is_startup_enabled() -> bool:
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_READ
        ) as key:
            winreg.QueryValueEx(key, APP_NAME)
            return True
    except OSError:
        return False


def set_startup_enabled(enabled: bool) -> bool:
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_SET_VALUE
        ) as key:
            if enabled:
                winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, startup_command())
            else:
                try:
                    winreg.DeleteValue(key, APP_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False


def load_tray_image(enabled: bool) -> Image.Image:
    logo_file = resource_path("assets/logo.png")
    if logo_file.exists():
        img = Image.open(logo_file).convert("RGBA").resize((64, 64), Image.LANCZOS)
        if not enabled:
            _r, _g, _b, a = img.split()
            gray = img.convert("L")
            img = Image.merge("RGBA", (gray, gray, gray, a))
        return img

    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    bg = (185, 239, 200, 255) if enabled else (119, 125, 138, 255)
    draw.rounded_rectangle((4, 4, 60, 60), radius=14, fill=bg)
    return img


def acquire_single_instance() -> wintypes.HANDLE | None:
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    handle = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        if handle:
            kernel32.CloseHandle(handle)
        return None
    return handle


def main() -> int:
    enable_dpi_awareness()
    mutex = acquire_single_instance()
    if mutex is None:
        return 0

    cfg = load_config()
    smoother = SmootherWorker(
        smoothness=cfg["smoothness"],
        step_multiplier=cfg["step_multiplier"],
        hz=cfg["hz"],
    )
    hook = MouseWheelHook(on_wheel=smoother.push)

    def on_toggle_enabled(enabled: bool) -> None:
        hook.enabled = enabled
        if not enabled:
            smoother.clear()
        tray.icon = load_tray_image(enabled)
        tray.update_menu()

    def on_tuning_change(ms: int, speed: float, hz: int) -> None:
        smoother.smoothness = ms / 1000.0
        smoother.step_multiplier = speed
        smoother.interval = 1.0 / max(hz, 30)

    def quit_app() -> None:
        hook.enabled = False
        hook.stop()
        smoother.stop()
        tray.stop()
        window.root.destroy()

    ico_file = resource_path("assets/logo.ico")
    window = SmoothScrollWindow(
        cfg=cfg,
        startup_enabled=is_startup_enabled(),
        on_toggle_enabled=on_toggle_enabled,
        on_toggle_startup=set_startup_enabled,
        on_tuning_change=on_tuning_change,
        on_save=save_config,
        on_minimize_tray=lambda: window.hide(),
        on_quit=quit_app,
        ico_path=str(ico_file) if ico_file.exists() else None,
    )

    if "--minimized" in sys.argv[1:]:
        window.hide()

    def toggle_from_tray() -> None:
        new_state = not hook.enabled
        on_toggle_enabled(new_state)
        window.sync_enabled_from_tray(new_state)

    menu = pystray.Menu(
        pystray.MenuItem(
            "Open Settings",
            lambda _i, _m: window.root.after(0, window.show),
            default=True,
        ),
        pystray.MenuItem(
            "Enabled",
            lambda _i, _m: window.root.after(0, toggle_from_tray),
            checked=lambda _m: hook.enabled,
        ),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Exit", lambda _i, _m: window.root.after(0, quit_app)),
    )
    tray = pystray.Icon(
        APP_NAME,
        load_tray_image(True),
        f"{APP_NAME} (Open Source)",
        menu,
    )

    smoother.start()
    hook.start()
    tray.run_detached()
    try:
        window.root.mainloop()
    finally:
        hook.stop()
        smoother.stop()
        tray.stop()
        ctypes.WinDLL("kernel32").CloseHandle(mutex)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
