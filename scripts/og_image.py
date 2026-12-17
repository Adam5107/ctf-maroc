"""Image d'aperçu (1200x630) affichée quand on partage le site sur WhatsApp, LinkedIn…
Usage : python3 scripts/og_image.py  (nécessite Pillow : pip install pillow)"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONTS = Path("/usr/share/fonts/opentype/inter")
OUT = Path(__file__).resolve().parent.parent / "site" / "og.png"
SAND, INK, RED, MUTED = "#f4ead8", "#1b1410", "#b3202a", "#6b5a4a"


def font(name, size):
    try:
        return ImageFont.truetype(str(FONTS / name), size)
    except OSError:
        return ImageFont.load_default(size)


def main():
    img = Image.new("RGB", (1200, 630), SAND)
    d = ImageDraw.Draw(img)
    for i in range(3):  # bandes rouges
        d.rectangle([0, 60 + i * 34, 1200, 72 + i * 34], fill=RED)
    d.text((80, 210), "CTF Maroc", font=font("InterDisplay-Black.otf", 132), fill=INK)
    d.text((84, 370), "Les CTF où tu peux aller, au Maroc et ailleurs", font=font("Inter-SemiBold.otf", 44), fill=INK)
    d.text((84, 440), "Sur place et online · étudiants de la 1re à la 5e année", font=font("Inter-Medium.otf", 34), fill=MUTED)
    d.text((84, 520), "Dates, quals, inscriptions, visa · flux Google Agenda", font=font("Inter-Medium.otf", 30), fill=MUTED)
    img.save(OUT, optimize=True)
    print(f"{OUT} ({OUT.stat().st_size // 1024} Ko)")


if __name__ == "__main__":
    main()
