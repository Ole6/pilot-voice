"""Draws the Pilot Funk icon (pilotfunk/resources/pilot-funk.ico and .png). Run: py tools/make_icon.py"""
import os

from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pilotfunk", "resources")
S = 1024                                         # draw large, scale down for sharp edges


def draw():
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 40, S - 40, S - 40), radius=220, fill=(18, 52, 112))
    d.rounded_rectangle((40, 40, S - 40, S // 2), radius=220, fill=(26, 74, 150))
    d.rectangle((40, S // 2 - 220, S - 40, S // 2), fill=(26, 74, 150))
    cx, cy = S // 2, S // 2 + 40
    # headset band
    d.arc((cx - 300, cy - 330, cx + 300, cy + 270), start=200, end=340, fill="white", width=70)
    # ear cups
    for x in (cx - 300, cx + 300):
        d.rounded_rectangle((x - 70, cy - 40, x + 70, cy + 190), radius=60, fill="white")
    # boom microphone
    d.arc((cx - 300, cy - 60, cx + 120, cy + 330), start=95, end=180, fill="white", width=40)
    d.ellipse((cx + 20, cy + 250, cx + 140, cy + 350), fill=(255, 196, 0))
    # radio waves
    for r, w in ((120, 34), (200, 34)):
        d.arc((cx + 80 - r, cy + 300 - r, cx + 80 + r, cy + 300 + r), start=290, end=350, fill=(255, 196, 0), width=w)
    return im


if __name__ == "__main__":
    big = draw()
    big.resize((256, 256), Image.LANCZOS).save(os.path.join(OUT, "pilot-funk.png"))
    big.resize((256, 256), Image.LANCZOS).save(os.path.join(OUT, "pilot-funk.ico"),
                                               sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("icon written to", os.path.abspath(OUT))
