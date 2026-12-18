"""Preview image (1200x630) shown when the site is shared on WhatsApp, LinkedIn...
Usage: python3 scripts/og_image.py  (needs Pillow: pip install pillow)"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONTS = Path("/usr/share/fonts/opentype/inter")
OUT = Path(__file__).resolve().parent.parent / "site" / "og.png"
BG, CARD, INK, ACCENT, MUTED, TEAL = "#0b0f19", "#121826", "#e7eaf3", "#818cf8", "#9aa4ba", "#5eead4"


def font(name, size):
    try:
        return ImageFont.truetype(str(FONTS / name), size)
    except OSError:
        return ImageFont.load_default(size)


def main():
    img = Image.new("RGB", (1200, 630), BG)
    d = ImageDraw.Draw(img)
    # Logo: rounded square with a flag, as in favicon.svg.
    d.rounded_rectangle([80, 80, 160, 160], radius=18, fill="#4f46e5")
    d.line([(107, 100), (107, 140)], fill="white", width=7)
    d.polygon([(110, 102), (138, 102), (131, 112), (138, 122), (110, 122)], fill="white")
    d.text((184, 92), "CTF Morocco", font=font("Inter-Bold.otf", 46), fill=INK)
    d.text((80, 220), "Find CTFs you can", font=font("InterDisplay-Black.otf", 84), fill=INK)
    d.text((80, 318), "actually attend.", font=font("InterDisplay-Black.otf", 84), fill=ACCENT)
    d.text((84, 450), "On-site in Morocco and abroad, plus online · for university students", font=font("Inter-Medium.otf", 30), fill=MUTED)
    x = 84
    for label in ("Qualifiers", "Deadlines", "Visa notes", "Calendar feed"):
        w = d.textlength(label, font=font("Inter-SemiBold.otf", 26)) + 36
        d.rounded_rectangle([x, 516, x + w, 562], radius=12, fill=CARD, outline="#232d43", width=2)
        d.text((x + 18, 524), label, font=font("Inter-SemiBold.otf", 26), fill=TEAL)
        x += w + 14
    img.save(OUT, optimize=True)
    print(f"{OUT} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
