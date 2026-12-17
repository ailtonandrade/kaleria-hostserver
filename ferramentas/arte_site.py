"""Desenha o fundo e as texturas do site (docs/img)."""
import math
import os
import random

import numpy as np
from PIL import Image

IMG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "img")


def textura(nome, cor, forca, semente, lado=320):
    """Ruido em varias escalas; emenda nas bordas porque o filtro e feito por Fourier."""
    r = np.random.default_rng(semente)
    f = np.hypot(np.fft.fftfreq(lado)[:, None], np.fft.fftfreq(lado)[None]) + 1 / lado
    n = np.fft.ifft2(np.fft.fft2(r.normal(size=(lado, lado))) / f ** 1.1).real
    n = (n - n.mean()) / n.std()
    Image.fromarray(np.clip(np.array(cor) + n[..., None] * forca, 0, 255).astype("uint8")).save(os.path.join(IMG, nome), quality=82, method=6)


def fundo():
    r = random.Random(7)
    p = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1000" preserveAspectRatio="xMidYMin slice"><defs>']
    for i, a, b in (("ceu", "#071233", "#3a63b8"), ("m1", "#4a6db4", "#2b4a8f"), ("m2", "#2a4687", "#16295c"), ("m3", "#14244f", "#0a1330"),
                    ("pa", "#31457c", "#1a2955"), ("pb", "#1d2d5c", "#101b3e"), ("chao", "#0c1737", "#060b1c")):
        p.append(f'<linearGradient id="{i}" x2="0" y2="1"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>')
    p.append('<radialGradient id="luz"><stop stop-color="#dfe9ff" stop-opacity=".55"/><stop offset="1" stop-color="#6f95e8" stop-opacity="0"/></radialGradient></defs>')
    p.append('<path fill="url(#ceu)" d="M0 0h1920v1000H0z"/>')
    for _ in range(150):
        p.append(f'<circle cx="{r.randint(0, 1920)}" cy="{r.randint(0, 420)}" r="{r.choice((.8, 1, 1.4, 2))}" fill="#e7efff" opacity="{r.uniform(.3, .95):.2f}"/>')
    p.append('<circle cx="1610" cy="190" r="330" fill="url(#luz)"/><circle cx="1610" cy="190" r="74" fill="#f3f1dc"/>'
             '<g fill="#d8d6bd"><circle cx="1586" cy="172" r="15"/><circle cx="1634" cy="214" r="20"/><circle cx="1626" cy="156" r="8"/></g>')

    def serra(base, alto, passo, cor):
        x, d = -60, f"M-60 1000V{base}"
        while x < 1980:
            x += r.randint(passo // 2, passo)
            d += f"L{x} {base - r.randint(alto // 3, alto)}"
            x += r.randint(passo // 2, passo)
            d += f"L{x} {base - r.randint(0, alto // 4)}"
        p.append(f'<path fill="url(#{cor})" d="{d}V1000z"/>')
    serra(560, 260, 190, "m1")
    serra(680, 210, 150, "m2")

    # Morro e castelo, com a luz vindo da lua, pela direita
    p.append('<g transform="translate(560 -62)"><path fill="url(#m3)" d="M-40 1000V660C60 600 120 520 210 470L520 455C600 520 640 640 800 720L980 1000z"/>')

    def torre(x, y, w, h, ponta=0):
        p.append(f'<path fill="url(#pa)" d="M{x} {y}h{w}v{h}h-{w}z"/><path fill="url(#pb)" d="M{x} {y}h{w * .62:.0f}v{h}h-{w * .62:.0f}z"/>')
        if ponta:
            p.append(f'<path fill="#40568f" d="M{x - 8} {y}L{x + w / 2} {y - ponta}L{x + w + 8} {y}z"/><path fill="#1a2856" d="M{x - 8} {y}L{x + w / 2} {y - ponta}L{x + w * .6:.0f} {y}z"/>')
        else:
            d = w / 7
            for i in range(0, 7, 2):
                p.append(f'<path fill="{"#31457c" if i > 3 else "#1d2d5c"}" d="M{x + i * d:.1f} {y - 13}h{d:.1f}v14h-{d:.1f}z"/>')
        for k in range(int(h // 75)):
            if r.random() < .8:
                wx, wy = x + w * r.choice((.35, .6)), y + 28 + k * 62
                p.append(f'<path fill="#ffc861" d="M{wx:.0f} {wy + 18}v-12q4-8 8 0v12z"/>')
    torre(215, 330, 310, 150)
    torre(330, 190, 96, 260)
    torre(240, 285, 64, 190, 88)
    torre(455, 262, 72, 210, 96)
    torre(190, 375, 48, 110, 60)
    torre(515, 365, 52, 105, 64)
    p.append('<path fill="#8f1f25" d="M378 177v-62l46 13-46 14z"/><path stroke="#0c1737" stroke-width="4" d="M378 178v-66"/></g>')

    def pinheiro(x, y, h):
        d = f"M{x} {y - h}"
        for lado in (1, -1):
            passos = [(i / 5, h * .2 * i / 5) for i in range(1, 6)]
            pts = [f"L{x + lado * (a + h * .03):.0f} {y - h + t * h:.0f}L{x + lado * a * .55:.0f} {y - h + t * h - 4:.0f}" for t, a in passos]
            d += "".join(pts) + f"L{x} {y}" + (f"M{x} {y - h}" if lado == 1 else "z")
        p.append(f'<path d="{d}"/>')
    p.append('<path fill="url(#chao)" d="M0 1000V840C300 770 620 850 960 830S1600 760 1920 820V1000z"/><g fill="#081029">')
    for x in list(range(-10, 400, 46)) + list(range(1500, 1940, 44)):
        pinheiro(x + r.randint(-12, 12), 880 + r.randint(0, 50), r.randint(170, 340))
    p.append('</g><path fill="#060b1c" d="M0 1000V925Q960 880 1920 925V1000z"/></svg>')
    with open(os.path.join(IMG, "fundo.svg"), "w", encoding="utf-8", newline="\n") as a:
        a.write("".join(p))


if __name__ == "__main__":
    textura("pergaminho.webp", (241, 224, 194), 3.6, 1)
    textura("pedra.webp", (34, 46, 78), 4.2, 2)
    fundo()
