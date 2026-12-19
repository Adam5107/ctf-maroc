"""PNG app icons (phone home screen), the same logo as favicon.svg.
Usage: python3 scripts/icons.py  (needs Pillow: pip install pillow)"""
from pathlib import Path

from PIL import Image

from logo import ORANGE, logo

SITE = Path(__file__).resolve().parent.parent / "site"


def icon(size: int, maskable: bool) -> Image.Image:
    if not maskable:
        return logo(size)
    # Maskable: full orange square (the phone crops it), drawing kept in the safe zone.
    img = Image.new("RGBA", (size, size), ORANGE)
    img.alpha_composite(logo(size, tile=False, scale=0.8))
    return img.convert("RGB")


def main():
    for size in (192, 512):
        icon(size, False).save(SITE / f"icon-{size}.png", optimize=True)
    icon(512, True).save(SITE / "icon-maskable-512.png", optimize=True)
    print("site/icon-192.png, site/icon-512.png, site/icon-maskable-512.png")


if __name__ == "__main__":
    main()
