"""The FlagMap logo (orange square, folded map, red flag), drawn with Pillow.
Same drawing as site/favicon.svg, on a 64x64 grid."""
from PIL import Image, ImageDraw

ORANGE, WHITE, FOLD, POLE, FLAG = "#e85d04", "#ffffff", "#f7c6a7", "#03071e", "#dc2f02"


def logo(size: int, tile: bool = True, scale: float = 1.0) -> Image.Image:
    """A size x size RGBA image. tile=False leaves out the rounded square (for a full-bleed background);
    scale shrinks the map and flag toward the center."""
    big = size * 4  # draw large, then shrink, for smooth edges
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = big / 64
    off = big * (1 - scale) / 2
    p = lambda x, y: (off + x * s * scale, off + y * s * scale)
    if tile:
        d.rounded_rectangle([0, 0, big - 1, big - 1], radius=15 * s, fill=ORANGE)
    d.polygon([p(11, 22), p(24, 17), p(39, 22), p(53, 17), p(53, 45), p(39, 50), p(24, 45), p(11, 50)], fill=WHITE)
    for a, b in (((24, 17), (24, 45)), ((39, 22), (39, 50))):
        d.line([p(*a), p(*b)], fill=FOLD, width=round(2 * s * scale))
    w = 3 * s * scale
    top, bottom = p(30, 21), p(30, 41)
    d.line([top, bottom], fill=POLE, width=round(w))
    for c in (top, bottom):
        d.ellipse([c[0] - w / 2, c[1] - w / 2, c[0] + w / 2, c[1] + w / 2], fill=POLE)
    d.polygon([p(31.5, 22), p(44.5, 22), p(41, 27), p(44.5, 32), p(31.5, 32)], fill=FLAG)
    return img.resize((size, size), Image.LANCZOS)
