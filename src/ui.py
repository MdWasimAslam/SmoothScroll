"""Pixel-perfect anti-aliased custom UI matching smoothscroll-mockup.html."""

from __future__ import annotations

import tkinter as tk
from typing import Callable

from PIL import Image, ImageDraw, ImageTk

THEMES = {
    "dark": {
        "window": "#191b20",
        "surface": "#202229",
        "surface_hover": "#282b33",
        "line": "#30333b",
        "text": "#f0f1f4",
        "secondary": "#a4a8b2",
        "muted": "#777d8a",
        "accent": "#b9efc8",
        "accent_ink": "#14291c",
        "track": "#353941",
        "close_hover": "#c84545",
        "dim_accent": "#5f7a68",
    },
    "light": {
        "window": "#fafaf8",
        "surface": "#f0f1ee",
        "surface_hover": "#e6e8e3",
        "line": "#dfe1dc",
        "text": "#20251f",
        "secondary": "#626a63",
        "muted": "#737b73",
        "accent": "#286746",
        "accent_ink": "#ffffff",
        "track": "#d5d9d3",
        "close_hover": "#c84545",
        "dim_accent": "#98b5a4",
    },
}

FONT_FAMILY = "Segoe UI"
SS = 4  # Supersampling factor for crisp anti-aliased graphics


def _aa_rounded_rect(
    w: int,
    h: int,
    r: float,
    fill: str,
    bg: str,
    outline: str | None = None,
    outline_w: int = 1,
) -> ImageTk.PhotoImage:
    img = Image.new("RGBA", (w * SS, h * SS), bg)
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        (0, 0, w * SS - 1, h * SS - 1),
        radius=r * SS,
        fill=fill,
        outline=outline,
        width=outline_w * SS if outline else 0,
    )
    return ImageTk.PhotoImage(img.resize((w, h), Image.LANCZOS))


def _aa_dot(size: int, color: str, bg: str) -> ImageTk.PhotoImage:
    img = Image.new("RGBA", (size * SS, size * SS), bg)
    draw = ImageDraw.Draw(img)
    draw.ellipse((0, 0, size * SS - 1, size * SS - 1), fill=color)
    return ImageTk.PhotoImage(img.resize((size, size), Image.LANCZOS))


class ToggleSwitch(tk.Canvas):
    """Anti-aliased 36x22 pill toggle switch."""

    def __init__(
        self,
        parent: tk.Widget,
        checked: bool = True,
        on_toggle: Callable[[bool], None] | None = None,
    ) -> None:
        super().__init__(parent, width=36, height=22, highlightthickness=0, bd=0, cursor="hand2")
        self.checked = checked
        self._on_toggle = on_toggle
        self._t: dict[str, str] = THEMES["dark"]
        self._bg: str = THEMES["dark"]["surface"]
        self._photo: ImageTk.PhotoImage | None = None
        self.bind("<Button-1>", self._click)
        self.redraw()

    def set_theme(self, theme: dict[str, str], bg: str) -> None:
        self._t = theme
        self._bg = bg
        self.configure(bg=bg)
        self.redraw()

    def set_checked(self, value: bool) -> None:
        self.checked = value
        self.redraw()

    def _click(self, _event: tk.Event) -> None:
        self.checked = not self.checked
        self.redraw()
        if self._on_toggle:
            self._on_toggle(self.checked)

    def redraw(self) -> None:
        self.delete("all")
        t = self._t
        w, h = 36, 22
        img = Image.new("RGBA", (w * SS, h * SS), self._bg)
        draw = ImageDraw.Draw(img)
        if self.checked:
            draw.rounded_rectangle(
                (1 * SS, 1 * SS, 35 * SS, 21 * SS), radius=10 * SS, fill=t["accent"]
            )
            draw.ellipse((19 * SS, 4 * SS, 33 * SS, 18 * SS), fill=t["accent_ink"])
        else:
            draw.rounded_rectangle(
                (1 * SS, 1 * SS, 35 * SS, 21 * SS),
                radius=10 * SS,
                fill=t["track"],
                outline=t["line"],
                width=SS,
            )
            draw.ellipse((4 * SS, 4 * SS, 18 * SS, 18 * SS), fill=t["secondary"])
        self._photo = ImageTk.PhotoImage(img.resize((w, h), Image.LANCZOS))
        self.create_image(0, 0, anchor="nw", image=self._photo)


class CustomSlider(tk.Canvas):
    """Anti-aliased 4px track + 13px circular thumb slider."""

    def __init__(
        self,
        parent: tk.Widget,
        min_val: float,
        max_val: float,
        step: float,
        value: float,
        on_change: Callable[[float], None] | None = None,
        width: int = 354,
    ) -> None:
        super().__init__(parent, width=width, height=20, highlightthickness=0, bd=0, cursor="hand2")
        self.min_val = min_val
        self.max_val = max_val
        self.step = step
        self.value = value
        self.enabled = True
        self._on_change = on_change
        self._width = width
        self._t: dict[str, str] = THEMES["dark"]
        self._bg: str = THEMES["dark"]["surface"]
        self._photo: ImageTk.PhotoImage | None = None
        self.bind("<Button-1>", self._drag)
        self.bind("<B1-Motion>", self._drag)
        self.redraw()

    def set_theme(self, theme: dict[str, str], bg: str) -> None:
        self._t = theme
        self._bg = bg
        self.configure(bg=bg)
        self.redraw()

    def set_value(self, val: float) -> None:
        self.value = max(self.min_val, min(self.max_val, val))
        self.redraw()

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        self.configure(cursor="hand2" if enabled else "arrow")
        self.redraw()

    def _drag(self, event: tk.Event) -> None:
        if not self.enabled:
            return
        pad = 7
        span = max(1, self._width - pad * 2)
        ratio = max(0.0, min(1.0, (event.x - pad) / span))
        raw = self.min_val + ratio * (self.max_val - self.min_val)
        snapped = round(raw / self.step) * self.step
        snapped = round(max(self.min_val, min(self.max_val, snapped)), 4)
        if snapped != self.value:
            self.value = snapped
            self.redraw()
            if self._on_change:
                self._on_change(self.value)

    def redraw(self) -> None:
        self.delete("all")
        t = self._t
        w, h = self._width, 20
        s = 2  # 2x supersampling keeps drag updates instantaneous (<0.4ms) and smooth
        pad = 7
        span = w - pad * 2
        ratio = (self.value - self.min_val) / max(1e-9, self.max_val - self.min_val)
        cx = pad + ratio * span
        cy = 10

        fill_col = t["accent"] if self.enabled else t["dim_accent"]
        img = Image.new("RGBA", (w * s, h * s), self._bg)
        draw = ImageDraw.Draw(img)

        draw.rounded_rectangle(
            (pad * s, (cy - 2) * s, (w - pad) * s, (cy + 2) * s),
            radius=2 * s,
            fill=t["track"],
        )
        if cx > pad + 2:
            draw.rounded_rectangle(
                (pad * s, (cy - 2) * s, cx * s, (cy + 2) * s),
                radius=2 * s,
                fill=fill_col,
            )
        r = 6.5
        draw.ellipse(
            ((cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s),
            fill=fill_col,
            outline=t["surface"],
            width=2 * s,
        )
        self._photo = ImageTk.PhotoImage(img.resize((w, h), Image.LANCZOS))
        self.create_image(0, 0, anchor="nw", image=self._photo)


class CanvasButton(tk.Canvas):
    """Crisp anti-aliased rounded button."""

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        width: int,
        height: int = 35,
        primary: bool = False,
        icon: str = "",
        command: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent, width=width, height=height, highlightthickness=0, bd=0, cursor="hand2")
        self.text = text
        self.icon = icon
        self._width = width
        self._height = height
        self.primary = primary
        self._command = command
        self._hovered = False
        self._t: dict[str, str] = THEMES["dark"]
        self._parent_bg: str = THEMES["dark"]["window"]
        self._photo: ImageTk.PhotoImage | None = None
        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Leave>", lambda _e: self._set_hover(False))
        self.bind("<Button-1>", lambda _e: self._command() if self._command else None)
        self.redraw()

    def set_theme(self, theme: dict[str, str], parent_bg: str) -> None:
        self._t = theme
        self._parent_bg = parent_bg
        self.configure(bg=parent_bg)
        self.redraw()

    def set_text(self, text: str) -> None:
        self.text = text
        self.redraw()

    def _set_hover(self, hovered: bool) -> None:
        self._hovered = hovered
        self.redraw()

    def redraw(self) -> None:
        self.delete("all")
        t = self._t
        if self.primary:
            bg = t["accent"]
            fg = t["accent_ink"]
            outline = None
        else:
            bg = t["surface"] if self._hovered else t["window"]
            fg = t["text"] if self._hovered else t["secondary"]
            outline = t["line"]

        self._photo = _aa_rounded_rect(
            self._width, self._height, 8, fill=bg, bg=self._parent_bg, outline=outline, outline_w=1
        )
        self.create_image(0, 0, anchor="nw", image=self._photo)
        label = f"{self.icon}  {self.text}".strip() if self.icon else self.text
        self.create_text(
            self._width / 2,
            self._height / 2,
            text=label,
            fill=fg,
            font=(FONT_FAMILY, 9, "bold" if self.primary else "normal"),
        )


class SmoothScrollWindow:
    """Pixel-perfect dark/light desktop window matching smoothscroll-mockup.html."""

    WIDTH = 430

    def __init__(
        self,
        cfg: dict,
        startup_enabled: bool,
        on_toggle_enabled: Callable[[bool], None],
        on_toggle_startup: Callable[[bool], bool],
        on_tuning_change: Callable[[int, float, int], None],
        on_save: Callable[[dict], None],
        on_minimize_tray: Callable[[], None],
        on_quit: Callable[[], None],
        ico_path: str | None = None,
    ) -> None:
        self.on_toggle_enabled = on_toggle_enabled
        self.on_toggle_startup = on_toggle_startup
        self.on_tuning_change = on_tuning_change
        self.on_save = on_save
        self.on_minimize_tray = on_minimize_tray
        self.on_quit = on_quit

        self.theme_name = cfg.get("theme", "dark")
        if self.theme_name not in THEMES:
            self.theme_name = "dark"
        self.enabled = True
        self.startup = startup_enabled
        self.smoothness = int(round(cfg["smoothness"] * 1000))
        self.speed = float(cfg["step_multiplier"])
        self.hz = int(cfg["hz"])
        self._saved_snapshot = (self.enabled, self.startup, self.smoothness, round(self.speed, 2), self.hz)

        self.root = tk.Tk()
        self.root.title("SmoothScroll")
        self.root.overrideredirect(True)
        self.root.resizable(False, False)
        if ico_path:
            try:
                self.root.iconbitmap(default=ico_path)
            except tk.TclError:
                pass

        self._drag_x = 0
        self._drag_y = 0
        self._menu_win: tk.Toplevel | None = None
        self._logo_photo: ImageTk.PhotoImage | None = None
        self._theme_photo: ImageTk.PhotoImage | None = None
        self._status_dot_photo: ImageTk.PhotoImage | None = None
        self._state_dot_photo: ImageTk.PhotoImage | None = None

        self._build()
        self.apply_theme(self.theme_name)
        self._center_window()

    def _center_window(self) -> None:
        self.root.update_idletasks()
        w = self.WIDTH
        h = self.root.winfo_reqheight()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = max(40, (sh - h) // 2)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def _start_drag(self, event: tk.Event) -> None:
        self._drag_x = event.x_root - self.root.winfo_x()
        self._drag_y = event.y_root - self.root.winfo_y()

    def _do_drag(self, event: tk.Event) -> None:
        self.root.geometry(f"+{event.x_root - self._drag_x}+{event.y_root - self._drag_y}")

    def _build(self) -> None:
        self.frame = tk.Frame(self.root, bd=0, highlightthickness=1)
        self.frame.pack(fill="both", expand=True)

        # --- Titlebar (39px) ---
        self.titlebar = tk.Frame(self.frame, height=39)
        self.titlebar.pack(fill="x")
        self.titlebar.pack_propagate(False)
        self.titlebar.bind("<Button-1>", self._start_drag)
        self.titlebar.bind("<B1-Motion>", self._do_drag)

        self.title_icon = tk.Label(self.titlebar, text="↕", font=(FONT_FAMILY, 10))
        self.title_icon.pack(side="left", padx=(15, 5))
        self.title_lbl = tk.Label(self.titlebar, text="SmoothScroll", font=(FONT_FAMILY, 9))
        self.title_lbl.pack(side="left")
        for w in (self.title_icon, self.title_lbl):
            w.bind("<Button-1>", self._start_drag)
            w.bind("<B1-Motion>", self._do_drag)

        self.close_btn = tk.Label(self.titlebar, text="✕", width=4, height=1, font=(FONT_FAMILY, 9), cursor="hand2")
        self.close_btn.pack(side="right", padx=(0, 8), pady=5)
        self.close_btn.bind("<Button-1>", lambda _e: self.on_quit())

        self.min_btn = tk.Label(self.titlebar, text="—", width=4, height=1, font=(FONT_FAMILY, 9), cursor="hand2")
        self.min_btn.pack(side="right", padx=(0, 2), pady=5)
        self.min_btn.bind("<Button-1>", lambda _e: self.on_minimize_tray())

        self.title_sep = tk.Frame(self.frame, height=1)
        self.title_sep.pack(fill="x")

        # --- Content ---
        self.content = tk.Frame(self.frame)
        self.content.pack(fill="x", padx=23, pady=(20, 18))

        # Brand Header
        self.brand = tk.Frame(self.content)
        self.brand.pack(fill="x", pady=(0, 22))

        self.logo_canvas = tk.Canvas(self.brand, width=43, height=43, highlightthickness=0, bd=0)
        self.logo_canvas.pack(side="left")

        brand_copy = tk.Frame(self.brand)
        brand_copy.pack(side="left", padx=(12, 0), fill="x", expand=True)
        self.brand_copy = brand_copy

        self.title_row = tk.Frame(brand_copy)
        self.title_row.pack(anchor="w")
        self.h1 = tk.Label(self.title_row, text="SmoothScroll", font=(FONT_FAMILY, 17, "bold"), padx=0, bd=0)
        self.h1.pack(side="left")
        self.h1_dot = tk.Label(self.title_row, text=".", font=(FONT_FAMILY, 17, "bold"), padx=0, bd=0)
        self.h1_dot.pack(side="left")

        self.subtitle = tk.Label(brand_copy, text="A smoother way to scroll.", font=(FONT_FAMILY, 9))
        self.subtitle.pack(anchor="w")

        self.theme_btn = tk.Canvas(self.brand, width=32, height=32, highlightthickness=0, bd=0, cursor="hand2")
        self.theme_btn.pack(side="right")
        self.theme_btn.bind("<Button-1>", lambda _e: self.toggle_theme())

        # General Section Header
        self.gen_head = tk.Frame(self.content)
        self.gen_head.pack(fill="x", pady=(0, 8))
        self.gen_eyebrow = tk.Label(self.gen_head, text="GENERAL", font=(FONT_FAMILY, 8, "bold"))
        self.gen_eyebrow.pack(side="left")

        self.status_wrap = tk.Frame(self.gen_head)
        self.status_wrap.pack(side="right")
        self.status_dot = tk.Canvas(self.status_wrap, width=7, height=7, highlightthickness=0, bd=0)
        self.status_dot.pack(side="left", padx=(0, 6))
        self.status_lbl = tk.Label(self.status_wrap, text="Enabled", font=(FONT_FAMILY, 8, "bold"))
        self.status_lbl.pack(side="left")

        # General Card
        self.gen_card = tk.Frame(self.content, highlightthickness=1)
        self.gen_card.pack(fill="x")

        self.row_enabled = tk.Frame(self.gen_card, height=57)
        self.row_enabled.pack(fill="x")
        self.row_enabled.pack_propagate(False)
        self.ico_mouse = tk.Label(self.row_enabled, text="🖱", font=(FONT_FAMILY, 12), width=3)
        self.ico_mouse.pack(side="left", padx=(8, 4))
        copy1 = tk.Frame(self.row_enabled)
        copy1.pack(side="left", fill="x", expand=True)
        self.copy1 = copy1
        self.lbl_smooth = tk.Label(copy1, text="Smooth scrolling", font=(FONT_FAMILY, 9, "bold"), anchor="w")
        self.lbl_smooth.pack(anchor="w")
        self.sub_smooth = tk.Label(copy1, text="Soften mouse wheel movement", font=(FONT_FAMILY, 8), anchor="w")
        self.sub_smooth.pack(anchor="w")
        self.sw_enabled = ToggleSwitch(self.row_enabled, checked=self.enabled, on_toggle=self._handle_enabled)
        self.sw_enabled.pack(side="right", padx=(0, 13))

        self.gen_div = tk.Frame(self.gen_card, height=1)
        self.gen_div.pack(fill="x")

        self.row_startup = tk.Frame(self.gen_card, height=57)
        self.row_startup.pack(fill="x")
        self.row_startup.pack_propagate(False)
        self.ico_power = tk.Label(self.row_startup, text="⏻", font=(FONT_FAMILY, 12), width=3)
        self.ico_power.pack(side="left", padx=(8, 4))
        copy2 = tk.Frame(self.row_startup)
        copy2.pack(side="left", fill="x", expand=True)
        self.copy2 = copy2
        self.lbl_startup = tk.Label(copy2, text="Launch at startup", font=(FONT_FAMILY, 9, "bold"), anchor="w")
        self.lbl_startup.pack(anchor="w")
        self.sub_startup = tk.Label(copy2, text="Start automatically with Windows", font=(FONT_FAMILY, 8), anchor="w")
        self.sub_startup.pack(anchor="w")
        self.sw_startup = ToggleSwitch(self.row_startup, checked=self.startup, on_toggle=self._handle_startup)
        self.sw_startup.pack(side="right", padx=(0, 13))

        # Scroll Tuning Section
        self.tune_head = tk.Frame(self.content)
        self.tune_head.pack(fill="x", pady=(20, 8))
        self.tune_eyebrow = tk.Label(self.tune_head, text="SCROLL TUNING", font=(FONT_FAMILY, 8, "bold"))
        self.tune_eyebrow.pack(side="left")
        self.reset_btn = tk.Label(self.tune_head, text="↺ Reset", font=(FONT_FAMILY, 8), cursor="hand2")
        self.reset_btn.pack(side="right")
        self.reset_btn.bind("<Button-1>", lambda _e: self._reset())

        self.tune_card = tk.Frame(self.content, highlightthickness=1)
        self.tune_card.pack(fill="x")

        self.sliders_pad = tk.Frame(self.tune_card)
        self.sliders_pad.pack(fill="x", padx=14, pady=(12, 10))

        self.smooth_val, self.sl_smooth, self.smooth_title, self.smooth_l, self.smooth_r = self._make_slider_row(
            "Smoothness", 10, 150, 5, self.smoothness, "Instant", "Fluid", self._on_smooth_change
        )
        self.speed_val, self.sl_speed, self.speed_title, self.speed_l, self.speed_r = self._make_slider_row(
            "Scroll speed", 0.25, 3.0, 0.05, self.speed, "Slow", "Fast", self._on_speed_change, top_pad=12
        )
        self.hz_val, self.sl_hz, self.hz_title, self.hz_l, self.hz_r = self._make_slider_row(
            "Refresh rate", 30, 240, 15, self.hz, "30 Hz", "240 Hz", self._on_hz_change, top_pad=12
        )

        # Try it out preview
        self.preview_box = tk.Canvas(self.content, width=382, height=82, highlightthickness=0, bd=0)
        self.preview_box.pack(fill="x", pady=(16, 0))
        self.preview_scroll = tk.Canvas(self.preview_box, width=356, height=45, highlightthickness=0, bd=0)
        self.preview_box.create_window(13, 30, anchor="nw", window=self.preview_scroll)
        self._build_preview_items()
        self.preview_scroll.bind("<MouseWheel>", self._on_preview_wheel)

        # --- Footer ---
        self.footer_sep = tk.Frame(self.frame, height=1)
        self.footer_sep.pack(fill="x")

        self.footer = tk.Frame(self.frame)
        self.footer.pack(fill="x", padx=23, pady=(13, 14))

        actions = tk.Frame(self.footer)
        actions.pack(fill="x")
        self.actions = actions

        self.btn_save = CanvasButton(actions, "Save changes", width=250, height=35, primary=True, icon="✓", command=self._save)
        self.btn_save.pack(side="left")

        self.btn_tray = CanvasButton(actions, "To tray", width=82, height=35, primary=False, command=self.on_minimize_tray)
        self.btn_tray.pack(side="left", padx=(8, 8))

        self.btn_more = CanvasButton(actions, "⋯", width=35, height=35, primary=False, command=self._toggle_more_menu)
        self.btn_more.pack(side="left")

        footer_bottom = tk.Frame(self.footer)
        footer_bottom.pack(fill="x", pady=(10, 0))
        self.footer_bottom = footer_bottom

        self.state_dot = tk.Canvas(footer_bottom, width=6, height=6, highlightthickness=0, bd=0)
        self.state_dot.pack(side="left", padx=(0, 6))
        self.state_lbl = tk.Label(footer_bottom, text="Active in background", font=(FONT_FAMILY, 8))
        self.state_lbl.pack(side="left")

        self.meta_lbl = tk.Label(footer_bottom, text="Open source · v1.0.0", font=(FONT_FAMILY, 8))
        self.meta_lbl.pack(side="right")

    def _make_slider_row(
        self,
        title: str,
        min_v: float,
        max_v: float,
        step: float,
        val: float,
        left_lbl: str,
        right_lbl: str,
        cb: Callable[[float], None],
        top_pad: int = 0,
    ):
        row = tk.Frame(self.sliders_pad)
        row.pack(fill="x", pady=(top_pad, 0))

        head = tk.Frame(row)
        head.pack(fill="x", pady=(0, 3))
        lbl = tk.Label(head, text=title, font=(FONT_FAMILY, 9, "bold"))
        lbl.pack(side="left")
        badge = tk.Label(head, text="", font=(FONT_FAMILY, 8, "bold"), width=7, pady=2, highlightthickness=1)
        badge.pack(side="right")

        slider = CustomSlider(row, min_v, max_v, step, val, on_change=cb, width=354)
        slider.pack(fill="x")

        sub = tk.Frame(row)
        sub.pack(fill="x")
        l_lbl = tk.Label(sub, text=left_lbl, font=(FONT_FAMILY, 7))
        l_lbl.pack(side="left")
        r_lbl = tk.Label(sub, text=right_lbl, font=(FONT_FAMILY, 7))
        r_lbl.pack(side="right")

        row._sub_frames = (row, head, sub)
        return badge, slider, lbl, l_lbl, r_lbl

    def _build_preview_items(self) -> None:
        self._preview_bars: list[tuple[int, int]] = []
        widths = [72, 90, 55, 81, 63, 95, 48, 76]
        for i in range(36):
            y = 8 + i * 14
            dot = self.preview_scroll.create_rectangle(10, y - 2, 14, y + 2, outline="")
            bar_w = int(315 * (widths[i % 8] / 100.0))
            bar = self.preview_scroll.create_rectangle(22, y - 1, 22 + bar_w, y + 2, outline="")
            self._preview_bars.append((dot, bar))
        self.preview_scroll.configure(scrollregion=(0, 0, 356, 8 + 36 * 14))

    def _on_preview_wheel(self, event: tk.Event) -> None:
        units = int(-event.delta / 30) or (-1 if event.delta > 0 else 1)
        self.preview_scroll.yview_scroll(units, "units")

    def _draw_logo_badge(self, t: dict[str, str]) -> None:
        c = self.logo_canvas
        c.delete("all")
        sz = 43
        ss = 8
        big = sz * ss
        img = Image.new("RGBA", (big, big), t["window"])
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle((0, 0, big - 1, big - 1), radius=12 * ss, fill=t["accent"])
        ink = t["accent_ink"]
        s = big / 32.0
        w = 2.0 * s

        def bez(p0, p1, p2, p3, steps=32):
            out = []
            for i in range(steps + 1):
                u = 1.0 - i / steps
                k = i / steps
                out.append((
                    u**3 * p0[0] + 3 * u**2 * k * p1[0] + 3 * u * k**2 * p2[0] + k**3 * p3[0],
                    u**3 * p0[1] + 3 * u**2 * k * p1[1] + 3 * u * k**2 * p2[1] + k**3 * p3[1],
                ))
            return out

        def stroke(pts):
            draw.line(pts, fill=ink, width=int(round(w)), joint="curve")
            r = w / 2.0
            for x, y in (pts[0], pts[-1]):
                draw.ellipse((x - r, y - r, x + r, y + r), fill=ink)

        c1 = bez((8*s, 7*s), (13*s, 7*s), (16*s, 10*s), (16*s, 15*s)) + [(16*s, 25*s)]
        stroke(c1)
        c2 = bez((16*s, 7*s), (21*s, 7*s), (24*s, 10*s), (24*s, 15*s)) + [(24*s, 18*s)]
        stroke(c2)
        stroke([(11*s, 20*s), (16*s, 25*s), (21*s, 20*s)])

        self._logo_photo = ImageTk.PhotoImage(img.resize((sz, sz), Image.LANCZOS))
        c.create_image(0, 0, anchor="nw", image=self._logo_photo)

    def _draw_theme_btn(self, t: dict[str, str]) -> None:
        c = self.theme_btn
        c.delete("all")
        self._theme_photo = _aa_rounded_rect(32, 32, 8, fill=t["window"], bg=t["window"], outline=t["line"], outline_w=1)
        c.create_image(0, 0, anchor="nw", image=self._theme_photo)
        icon = "☀" if self.theme_name == "dark" else "☾"
        c.create_text(16, 16, text=icon, fill=t["secondary"], font=(FONT_FAMILY, 11))

    def _draw_preview_box(self, t: dict[str, str]) -> None:
        c = self.preview_box
        c.delete("outline")
        c.create_rectangle(1, 1, 381, 81, outline=t["line"], dash=(4, 3), tags="outline")
        c.create_text(14, 14, anchor="w", text="↕  Try it out", fill=t["secondary"], font=(FONT_FAMILY, 8, "bold"), tags="outline")
        c.create_text(368, 14, anchor="e", text="Scroll here to test", fill=t["muted"], font=(FONT_FAMILY, 8), tags="outline")
        self.preview_scroll.configure(bg=t["surface"])
        for dot, bar in self._preview_bars:
            self.preview_scroll.itemconfig(dot, fill=t["accent"])
            self.preview_scroll.itemconfig(bar, fill=t["track"])

    def toggle_theme(self) -> None:
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        self.apply_theme(self.theme_name)

    def apply_theme(self, name: str) -> None:
        t = THEMES[name]
        self.root.configure(bg=t["window"])
        self.frame.configure(bg=t["window"], highlightbackground=t["line"], highlightcolor=t["line"])

        for w in (self.titlebar, self.title_icon, self.title_lbl, self.close_btn, self.min_btn):
            w.configure(bg=t["window"])
        self.title_icon.configure(fg=t["secondary"])
        self.title_lbl.configure(fg=t["muted"])
        self.min_btn.configure(fg=t["secondary"])
        self.close_btn.configure(fg=t["secondary"])
        self.min_btn.bind("<Enter>", lambda _e: self.min_btn.configure(bg=t["surface_hover"], fg=t["text"]))
        self.min_btn.bind("<Leave>", lambda _e: self.min_btn.configure(bg=t["window"], fg=t["secondary"]))
        self.close_btn.bind("<Enter>", lambda _e: self.close_btn.configure(bg=t["close_hover"], fg="#ffffff"))
        self.close_btn.bind("<Leave>", lambda _e: self.close_btn.configure(bg=t["window"], fg=t["secondary"]))
        self.title_sep.configure(bg=t["line"])

        for w in (self.content, self.brand, self.brand_copy, self.title_row, self.logo_canvas,
                  self.theme_btn, self.gen_head, self.status_wrap, self.status_dot,
                  self.tune_head, self.preview_box, self.footer, self.actions, self.footer_bottom, self.state_dot):
            w.configure(bg=t["window"])

        self.h1.configure(bg=t["window"], fg=t["text"])
        self.h1_dot.configure(bg=t["window"], fg=t["accent"])
        self.subtitle.configure(bg=t["window"], fg=t["secondary"])
        self.gen_eyebrow.configure(bg=t["window"], fg=t["muted"])
        self.tune_eyebrow.configure(bg=t["window"], fg=t["muted"])
        self.reset_btn.configure(bg=t["window"], fg=t["secondary"])
        self.meta_lbl.configure(bg=t["window"], fg=t["muted"])
        self.state_lbl.configure(bg=t["window"], fg=t["muted"])
        self.footer_sep.configure(bg=t["line"])

        self._draw_logo_badge(t)
        self._draw_theme_btn(t)
        self._draw_preview_box(t)

        # General card
        self.gen_card.configure(bg=t["surface"], highlightbackground=t["line"], highlightcolor=t["line"])
        self.gen_div.configure(bg=t["line"])
        for w in (self.row_enabled, self.row_startup, self.copy1, self.copy2):
            w.configure(bg=t["surface"])
        for w in (self.lbl_smooth, self.lbl_startup):
            w.configure(bg=t["surface"], fg=t["text"])
        self.ico_mouse.configure(bg=t["surface"], fg=t["secondary"])
        self.ico_power.configure(bg=t["surface"], fg=t["secondary"])
        self.sub_smooth.configure(bg=t["surface"], fg=t["muted"])
        self.sub_startup.configure(bg=t["surface"], fg=t["muted"])
        self.sw_enabled.set_theme(t, t["surface"])
        self.sw_startup.set_theme(t, t["surface"])

        # Tuning card
        self.tune_card.configure(bg=t["surface"], highlightbackground=t["line"], highlightcolor=t["line"])
        self.sliders_pad.configure(bg=t["surface"])
        for row_widget in self.sliders_pad.winfo_children():
            for f in getattr(row_widget, "_sub_frames", ()):
                f.configure(bg=t["surface"])
        for badge in (self.smooth_val, self.speed_val, self.hz_val):
            badge.configure(bg=t["window"], fg=t["text"], highlightbackground=t["line"], highlightcolor=t["line"])
        for lbl in (self.smooth_title, self.speed_title, self.hz_title):
            lbl.configure(bg=t["surface"], fg=t["text"])
        for lbl in (self.smooth_l, self.smooth_r, self.speed_l, self.speed_r, self.hz_l, self.hz_r):
            lbl.configure(bg=t["surface"], fg=t["muted"])
        for sl in (self.sl_smooth, self.sl_speed, self.sl_hz):
            sl.set_theme(t, t["surface"])

        self.btn_save.set_theme(t, t["window"])
        self.btn_tray.set_theme(t, t["window"])
        self.btn_more.set_theme(t, t["window"])
        self._refresh_state()

    def _refresh_state(self) -> None:
        t = THEMES[self.theme_name]
        self.smooth_val.configure(text=f"{self.smoothness} ms")
        self.speed_val.configure(text=f"{self.speed:.2f}×")
        self.hz_val.configure(text=f"{self.hz} Hz")

        for sl in (self.sl_smooth, self.sl_speed, self.sl_hz):
            sl.set_enabled(self.enabled)

        self.status_dot.delete("all")
        dot_col = t["accent"] if self.enabled else t["muted"]
        self._status_dot_photo = _aa_dot(7, dot_col, t["window"])
        self.status_dot.create_image(0, 0, anchor="nw", image=self._status_dot_photo)
        self.status_lbl.configure(
            bg=t["window"],
            fg=t["accent"] if self.enabled else t["muted"],
            text="Enabled" if self.enabled else "Disabled",
        )

        cur = (self.enabled, self.startup, self.smoothness, round(self.speed, 2), self.hz)
        dirty = cur != self._saved_snapshot
        self.state_dot.delete("all")
        sdot_col = t["muted"] if (dirty or not self.enabled) else t["accent"]
        self._state_dot_photo = _aa_dot(6, sdot_col, t["window"])
        self.state_dot.create_image(0, 0, anchor="nw", image=self._state_dot_photo)
        if dirty:
            self.state_lbl.configure(text="Unsaved changes")
        elif self.enabled:
            self.state_lbl.configure(text="Active in background")
        else:
            self.state_lbl.configure(text="Scrolling disabled")

    def _handle_enabled(self, val: bool) -> None:
        self.enabled = val
        self.on_toggle_enabled(val)
        self._refresh_state()

    def _handle_startup(self, val: bool) -> None:
        if self.on_toggle_startup(val):
            self.startup = val
        else:
            self.sw_startup.set_checked(self.startup)
        self._refresh_state()

    def _on_smooth_change(self, val: float) -> None:
        self.smoothness = int(round(val))
        self.on_tuning_change(self.smoothness, self.speed, self.hz)
        self._refresh_state()

    def _on_speed_change(self, val: float) -> None:
        self.speed = round(val, 2)
        self.on_tuning_change(self.smoothness, self.speed, self.hz)
        self._refresh_state()

    def _on_hz_change(self, val: float) -> None:
        self.hz = int(round(val))
        self.on_tuning_change(self.smoothness, self.speed, self.hz)
        self._refresh_state()

    def _reset(self) -> None:
        self.smoothness = 65
        self.speed = 1.0
        self.hz = 120
        self.sl_smooth.set_value(self.smoothness)
        self.sl_speed.set_value(self.speed)
        self.sl_hz.set_value(self.hz)
        self.on_tuning_change(self.smoothness, self.speed, self.hz)
        self._refresh_state()

    def _save(self) -> None:
        cfg = {
            "smoothness": round(self.smoothness / 1000.0, 3),
            "step_multiplier": round(self.speed, 2),
            "hz": int(self.hz),
            "theme": self.theme_name,
        }
        self.on_save(cfg)
        self._saved_snapshot = (self.enabled, self.startup, self.smoothness, round(self.speed, 2), self.hz)
        self._refresh_state()
        self.btn_save.set_text("Saved")
        self.root.after(1500, lambda: self.btn_save.set_text("Save changes"))

    def _toggle_more_menu(self) -> None:
        if self._menu_win and self._menu_win.winfo_exists():
            self._menu_win.destroy()
            self._menu_win = None
            return
        t = THEMES[self.theme_name]
        menu = tk.Toplevel(self.root)
        menu.overrideredirect(True)
        menu.configure(bg=t["line"], padx=1, pady=1)
        x = self.btn_more.winfo_rootx() - 105
        y = self.btn_more.winfo_rooty() - 42
        menu.geometry(f"140x36+{x}+{y}")
        btn = tk.Label(
            menu,
            text="↪  Quit app",
            bg=t["window"],
            fg=t["text"],
            font=(FONT_FAMILY, 9),
            anchor="w",
            padx=12,
            cursor="hand2",
        )
        btn.pack(fill="both", expand=True)
        btn.bind("<Enter>", lambda _e: btn.configure(bg=t["surface_hover"]))
        btn.bind("<Leave>", lambda _e: btn.configure(bg=t["window"]))
        btn.bind("<Button-1>", lambda _e: (menu.destroy(), self.on_quit()))
        menu.bind("<FocusOut>", lambda _e: menu.destroy())
        menu.focus_force()
        self._menu_win = menu

    def sync_enabled_from_tray(self, enabled: bool) -> None:
        self.enabled = enabled
        self.sw_enabled.set_checked(enabled)
        self._refresh_state()

    def show(self) -> None:
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def hide(self) -> None:
        if self._menu_win and self._menu_win.winfo_exists():
            self._menu_win.destroy()
        self.root.withdraw()
