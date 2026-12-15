"""Gera o visual moderno da HUD a partir das imagens originais do OTClient (precisa do Pillow).
Uso: python tema.py            aplica o tema
     python tema.py original   volta ao visual de pedra"""
import io
import os
import sys
import zipfile

import numpy as np
from PIL import Image, ImageFilter

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTAS = ("ui", "inventory", "options", "topbuttons", "healthmana", "automap")
# brilho original -> cor nova (ardosia azulada)
RAMPA = [(0, 6, 7, 10), (35, 14, 16, 22), (52, 20, 23, 31), (72, 28, 32, 42), (90, 38, 43, 56),
         (120, 62, 70, 90), (160, 128, 137, 160), (210, 206, 212, 226), (255, 255, 255, 255)]
OURO = (201, 152, 62)


def alisar(lum, visivel):
    """Tira o ruido de pedra: junta os tons parecidos em poucas cores lisas, mantendo bordas e icones."""
    med = np.asarray(Image.fromarray(lum.astype("uint8")).filter(ImageFilter.MedianFilter(5))).astype(float)
    base = np.where(np.abs(lum - med) < 20, med, lum)
    saida, livre = base.copy(), visivel & (base > 25) & (base < 105)
    total = max(1, visivel.sum())
    for _ in range(4):
        h = np.bincount(base[livre].astype(int), minlength=256).astype(float)
        h = np.convolve(h, np.ones(9), "same")
        if h.max() < total * 0.06:
            break
        tom = int(h.argmax())
        perto = livre & (np.abs(base - tom) <= 12)
        saida[perto] = tom
        livre &= ~perto
    return saida


def modernizar(img, realce=0):
    a = np.asarray(img.convert("RGBA")).astype(float)
    rgb, alfa = a[..., :3], a[..., 3]
    cinza = (rgb.max(-1) - rgb.min(-1)) < 14  # icones coloridos ficam como estao
    if not (cinza & (alfa > 0)).any():
        return None
    lum = rgb.mean(-1)
    if min(img.size) >= 14:
        lum = np.where(cinza, alisar(lum, cinza & (alfa > 0)), lum)
    lum = np.where((lum > 40) & (lum < 130), lum + realce, lum)
    xs = [r[0] for r in RAMPA]
    novo = np.stack([np.interp(lum, xs, [r[i + 1] for r in RAMPA]) for i in range(3)], -1)
    saida = np.where(cinza[..., None], novo, rgb)
    return Image.fromarray(np.dstack([saida, alfa]).round().astype("uint8"))


def espaco_de_item(img):
    """Quadro liso e nitido para os espacos de inventario."""
    w, h = img.size
    for x in range(w):
        for y in range(h):
            al = img.getpixel((x, y))[3]
            borda = x in (0, w - 1) or y in (0, h - 1)
            img.putpixel((x, y), (*((56, 63, 82) if borda else (19, 22, 30)), al))


def faixa_dourada(img, y):
    for x in range(2, img.width - 2):
        r, g, b, al = img.getpixel((x, y))
        img.putpixel((x, y), (*[int(c * .45 + o * .55) for c, o in zip((r, g, b), OURO)], al))


def main():
    voltar = sys.argv[1:] == ["original"]
    z = zipfile.ZipFile(os.path.join(AQUI, "downloads", "otclient-src.zip"))
    n = 0
    for nome in z.namelist():
        rel = nome.split("/", 1)[1]
        p = rel.split("/")
        if p[:2] != ["data", "images"] or len(p) < 4 or p[2] not in PASTAS or not rel.endswith(".png"):
            continue
        bruto = z.read(nome)
        if not voltar:
            original = Image.open(io.BytesIO(bruto))
            if getattr(original, "is_animated", False):
                continue
            botao = p[2] == 'ui' and p[-1].startswith(('button', 'tabbutton', 'combobox', 'console_button'))
            img = modernizar(original, 14 if botao else 0)
            if img is None:
                continue
            if rel.endswith(("ui/miniwindow_header.png", "ui/miniwindow.png")):
                faixa_dourada(img, 15)
            if rel.endswith(("ui/containerslot.png", "ui/item.png")):
                espaco_de_item(img)
            b = io.BytesIO()
            img.save(b, "PNG")
            bruto = b.getvalue()
        with open(os.path.join(AQUI, "cliente", *p), "wb") as f:
            f.write(bruto)
        n += 1
    print(n, "imagens", "restauradas" if voltar else "modernizadas")


main()
