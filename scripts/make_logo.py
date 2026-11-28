"""Generate SmoothScroll logo assets matching the mockup (#b9efc8 / #14291c)."""

from pathlib import Path
from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def _cubic_bezier(
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    p3: tuple[float, float],
    steps: int = 32,
) -> list[tuple[float, float]]:
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1.0 - t
        x = u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def _stroke_polyline(
    draw: ImageDraw.ImageDraw,
    pts: list[tuple[float, float]],
    color: tuple[int, int, int, int],
    width: float,
) -> None:
    draw.line(pts, fill=color, width=int(round(width)), joint="curve")
    r = width / 2.0
    for x, y in (pts[0], pts[-1]):
        draw.ellipse((x - r, y - r, x + r, y + r), fill=color)


def draw_logo(size: int = 256) -> Image.Image:
    ss = 4
    big = size * ss
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    pad = int(big * 0.04)
    radius = int(big * 0.26)
    draw.rounded_rectangle(
        (pad, pad, big - pad, big - pad),
        radius=radius,
        fill=(185, 239, 200, 255),
    )

    ink = (20, 41, 28, 255)
    s = big / 32.0
    w = 2.0 * s

    def pt(x: float, y: float) -> tuple[float, float]:
        return (x * s, y * s)

    # M8 7c5 0 8 3 8 8v10
    curve1 = _cubic_bezier(pt(8, 7), pt(13, 7), pt(16, 10), pt(16, 15))
    curve1.append(pt(16, 25))
    _stroke_polyline(draw, curve1, ink, w)

    # M16 7c5 0 8 3 8 8v3
    curve2 = _cubic_bezier(pt(16, 7), pt(21, 7), pt(24, 10), pt(24, 15))
    curve2.append(pt(24, 18))
    _stroke_polyline(draw, curve2, ink, w)

    # M11 20l5 5 5-5
    _stroke_polyline(draw, [pt(11, 20), pt(16, 25), pt(21, 20)], ink, w)
    return img.resize((size, size), Image.Resampling.LANCZOS)


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    logo = draw_logo(256)
    logo.save(ASSETS / "logo.png", format="PNG")
    logo.save(
        ASSETS / "logo.ico",
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )


if __name__ == "__main__":
    main()
