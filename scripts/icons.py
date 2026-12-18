"""PNG app icons (phone home screen), drawn like favicon.svg.
Usage: python3 scripts/icons.py  (needs Pillow: pip install pillow)"""
from pathlib import Path

from PIL import Image, ImageDraw

SITE = Path(__file__).resolve().parent.parent / "site"
BG, FG = "#e85d04", "#ffffff"


def icon(size: int, maskable: bool) -> Image.Image:
    s = size / 64
    img = Image.new("RGB", (size, size), BG)
    d = ImageDraw.Draw(img)
    if not maskable:  # rounded corners like the favicon; the maskable icon stays square (the phone crops it)
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([0, 0, size - 1, size - 1], radius=14 * s, fill=BG)
    k = 0.8 if maskable else 1.0  # safe zone of a maskable icon: the drawing shrunk to the center
    off = size * (1 - k) / 2
    p = lambda x, y: (off + x * s * k, off + y * s * k)
    w = 5 * s * k
    d.line([p(22, 14), p(22, 50)], fill=FG, width=round(w))
    d.ellipse([p(22, 14)[0] - w / 2, p(22, 14)[1] - w / 2, p(22, 14)[0] + w / 2, p(22, 14)[1] + w / 2], fill=FG)
    d.ellipse([p(22, 50)[0] - w / 2, p(22, 50)[1] - w / 2, p(22, 50)[0] + w / 2, p(22, 50)[1] + w / 2], fill=FG)
    d.polygon([p(24, 16), p(46, 16), p(40, 25), p(46, 34), p(24, 34)], fill=FG)
    return img


def main():
    for size in (192, 512):
        icon(size, False).save(SITE / f"icon-{size}.png", optimize=True)
    icon(512, True).save(SITE / "icon-maskable-512.png", optimize=True)
    print("site/icon-192.png, site/icon-512.png, site/icon-maskable-512.png")


if __name__ == "__main__":
    main()
