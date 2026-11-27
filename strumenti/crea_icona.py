"""Disegna l'icona del programma (sensore con onde) e la salva in icona.ico e icona.png."""
import math
from pathlib import Path

from PIL import Image, ImageDraw

RADICE = Path(__file__).resolve().parent.parent
S = 1024                                   # si disegna grande e poi si rimpicciolisce (bordi lisci)
BIANCO = (255, 255, 255, 255)


def disegna():
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # fondo: quadrato arrotondato blu, con sfumatura come il pannello
    fondo = Image.new("RGBA", (S, S))
    fd = ImageDraw.Draw(fondo)
    for y in range(S):
        t = y / S
        fd.line([(0, y), (S, y)], fill=(int(18 - 10 * t), int(52 - 30 * t), int(190 - 120 * t), 255))
    maschera = Image.new("L", (S, S), 0)
    ImageDraw.Draw(maschera).rounded_rectangle([0, 0, S - 1, S - 1], radius=210, fill=255)
    img.paste(fondo, (0, 0), maschera)

    # sensore: parte larga in alto e "gobba" sotto
    cx = S // 2
    d.rounded_rectangle([cx - 220, 150, cx + 220, 300], radius=75, fill=BIANCO)
    d.rounded_rectangle([cx - 120, 250, cx + 120, 375], radius=55, fill=BIANCO)

    # onde: archi che si allargano verso il basso, con le punte arrotondate
    spessore = 54
    centro_y = 100
    for raggio, mezza in ((395, 125), (510, 205), (625, 285), (740, 365)):
        ang = math.degrees(math.asin(min(1, mezza / raggio)))
        box = [cx - raggio, centro_y - raggio, cx + raggio, centro_y + raggio]
        d.arc(box, 90 - ang, 90 + ang, fill=BIANCO, width=spessore)
        r_medio = raggio - spessore / 2
        for a in (90 - ang, 90 + ang):
            px = cx + r_medio * math.cos(math.radians(a))
            py = centro_y + r_medio * math.sin(math.radians(a))
            d.ellipse([px - spessore / 2, py - spessore / 2, px + spessore / 2, py + spessore / 2], fill=BIANCO)
    return img


def main():
    img = disegna()
    img.resize((256, 256), Image.LANCZOS).save(RADICE / "icona.png")
    img.resize((256, 256), Image.LANCZOS).save(RADICE / "ui" / "icona.png")    # per il pannello impostazioni
    img.resize((256, 256), Image.LANCZOS).save(
        RADICE / "icona.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("Icona salvata: icona.ico e icona.png")


if __name__ == "__main__":
    main()
