"""Icônes PNG de l'application (écran d'accueil du téléphone), dessinées comme favicon.svg.
Usage : python3 scripts/icons.py  (nécessite Pillow : pip install pillow)"""
from pathlib import Path

from PIL import Image, ImageDraw

SITE = Path(__file__).resolve().parent.parent / "site"
RED, SAND = "#b3202a", "#f4ead8"


def icon(size: int, maskable: bool) -> Image.Image:
    s = size / 64
    img = Image.new("RGB", (size, size), RED)
    d = ImageDraw.Draw(img)
    if not maskable:  # coins arrondis comme le favicon ; l'icône « maskable » reste carrée (le téléphone découpe)
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([0, 0, size - 1, size - 1], radius=14 * s, fill=RED)
    k = 0.8 if maskable else 1.0  # zone sûre d'une icône maskable : le dessin rétréci au centre
    off = size * (1 - k) / 2
    p = lambda x, y: (off + x * s * k, off + y * s * k)
    w = 5 * s * k
    d.line([p(20, 12), p(20, 52)], fill=SAND, width=round(w))
    d.ellipse([p(20, 12)[0] - w / 2, p(20, 12)[1] - w / 2, p(20, 12)[0] + w / 2, p(20, 12)[1] + w / 2], fill=SAND)
    d.ellipse([p(20, 52)[0] - w / 2, p(20, 52)[1] - w / 2, p(20, 52)[0] + w / 2, p(20, 52)[1] + w / 2], fill=SAND)
    d.polygon([p(22, 14), p(46, 14), p(40, 23), p(46, 32), p(22, 32)], fill=SAND)
    return img


def main():
    for size in (192, 512):
        icon(size, False).save(SITE / f"icon-{size}.png", optimize=True)
    icon(512, True).save(SITE / "icon-maskable-512.png", optimize=True)
    print("site/icon-192.png, site/icon-512.png, site/icon-maskable-512.png")


if __name__ == "__main__":
    main()
