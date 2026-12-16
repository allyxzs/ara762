#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460): jardim com cerca de
madeira, placas de violações e flores; o GIF faz as placas brotarem."""
from PIL import Image, ImageDraw, ImageFont
import os

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W, H = 820, 460
PLACAS = [("sem opt-in", 2, (192, 57, 43)), ("identificador", 6, (211, 84, 0)),
          ("sensível", 2, (142, 68, 173)), ("retenção", 3, (183, 149, 11)),
          ("texto livre", 1, (36, 113, 163)), ("grupo < k", 2, (97, 106, 107))]


def fonte(tam, negrito=False):
    nomes = ["/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if negrito
             else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for n in nomes:
        if os.path.exists(n):
            return ImageFont.truetype(n, tam)
    return ImageFont.load_default()


def cena(placas_visiveis=6):
    img = Image.new("RGB", (W, H), (223, 240, 216))
    d = ImageDraw.Draw(img)
    # cerca de madeira
    for x in range(10, W, 46):
        d.polygon([(x, 58), (x + 17, 34), (x + 34, 58), (x + 34, 118), (x, 118)],
                  fill=(176, 137, 84), outline=(125, 90, 56))
    d.rectangle([0, 74, W, 86], fill=(138, 104, 68))
    d.text((410, 140), "ARA 762 · Telemetria Ética", font=fonte(29, True),
           fill=(39, 77, 29), anchor="mm")
    d.text((410, 170), "conte as flores, não siga quem passeia · nota 29/100 na demo",
           font=fonte(15), fill=(61, 107, 48), anchor="mm")
    # grama
    d.rectangle([0, 356, W, H], fill=(124, 182, 104))
    for i in range(70):
        x = (i * 113 + 17) % W
        d.line([x, 448, x + 4, 428 - (i % 4) * 5], fill=(93, 163, 76), width=2)
    for i, (rotulo, qtd, cor) in enumerate(PLACAS[:placas_visiveis]):
        cx = 82 + i * 132
        altura = 46 + qtd * 16
        topo = 356 - altura
        d.rectangle([cx - 5, topo + 40, cx + 5, 356], fill=(138, 104, 68))
        d.rounded_rectangle([cx - 56, topo, cx + 56, topo + 52], radius=6,
                            fill=(166, 124, 82), outline=(125, 90, 56), width=3)
        d.text((cx, topo + 18), str(qtd), font=fonte(22, True),
               fill=(255, 248, 234), anchor="mm")
        d.text((cx, topo + 40), rotulo, font=fonte(11), fill=(255, 248, 234), anchor="mm")
        for f in range(qtd):
            fx = cx - 36 + (f % 4) * 24
            fy = 382 + (f // 4) * 24
            for dx, dy in [(-6, 0), (6, 0), (0, -6), (0, 6)]:
                d.ellipse([fx + dx - 5, fy + dy - 5, fx + dx + 5, fy + dy + 5], fill=cor)
            d.ellipse([fx - 4, fy - 4, fx + 4, fy + 4], fill=(255, 243, 176))
    d.text((410, 442), "NÃO PISE · k=5 · retenção máx. 90 dias · 127.0.0.1:7620",
           font=fonte(14, True), fill=(39, 77, 29), anchor="mm")
    return img


def main():
    os.makedirs(os.path.join(RAIZ, "assets"), exist_ok=True)
    cena().save(os.path.join(RAIZ, "assets", "print.png"))
    quadros = [cena(q) for q in range(0, 7)] + [cena(6)] * 3
    quadros[0].save(os.path.join(RAIZ, "assets", "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=260, loop=0)
    print("print.png e demo.gif gerados")


if __name__ == "__main__":
    main()
