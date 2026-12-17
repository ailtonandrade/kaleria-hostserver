"""Desenha o logo, os paineis e os botoes da tela inicial do cliente (precisa do Pillow e numpy; so para quem for editar o visual)."""
import os

import numpy as np
import pix
import textos
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTES = "C:/Windows/Fonts/"
PAINEL, TITULO = (28, 32, 42), (18, 21, 29)
OURO = [(0, (70, 38, 10)), (.25, (150, 92, 26)), (.5, (222, 164, 62)), (.75, (255, 219, 128)), (1, (255, 250, 222))]
ACO = [(0, (24, 28, 38)), (.3, (78, 88, 108)), (.55, (150, 162, 184)), (.8, (214, 223, 238)), (1, (255, 255, 255))]


def metal(mascara, rampa, relevo, brilho=1.0):
    """Transforma uma mascara em metal lapidado, com luz vindo de cima a esquerda."""
    m = np.asarray(mascara).astype(float) / 255
    alt = sum(np.asarray(mascara.filter(ImageFilter.GaussianBlur(r))).astype(float) / 255 for r in (relevo / 3, relevo / 1.5, relevo)) / 3
    gy, gx = np.gradient(alt * relevo * 2.1)
    luz = (-gx * .55 - gy * .85) / np.sqrt(gx ** 2 + gy ** 2 + .35)
    ys = np.where(m.max(1) > .1)[0]
    t = np.clip((np.arange(m.shape[0]) - ys[0]) / max(1, ys[-1] - ys[0]), 0, 1)[:, None]
    tom = np.clip((.60 - .20 * t + .10 * np.sin(t * 9) + luz * .55) * brilho, 0, 1)
    p = [x[0] for x in rampa]
    cor = np.stack([np.interp(tom, p, [x[1][i] for x in rampa]) for i in range(3)], -1)
    return Image.fromarray(np.dstack([cor, m * 255]).round().astype("uint8"))


def contorno(mascara, px):
    return mascara.filter(ImageFilter.GaussianBlur(px / 2)).point(lambda v: min(255, v * 6))


def chapado(mascara, cor, forca=1.0):
    im = Image.new("RGBA", mascara.size, (*cor, 0))
    im.putalpha(mascara.point(lambda v: int(v * forca)))
    return im


def fazer_logo():
    w, h = 1800, 620
    logo = Image.new("RGBA", (w, h))

    def novo():
        m = Image.new("L", (w, h))
        return m, ImageDraw.Draw(m)

    def por(mascara, rampa, relevo, borda=12, brilho=1.0):
        logo.alpha_composite(chapado(contorno(mascara, borda), (10, 8, 8)))
        logo.alpha_composite(metal(mascara, rampa, relevo, brilho))

    # espada deitada atras das letras, ponta para a direita
    y = 322
    lam, d = novo()
    d.polygon([(330, y - 25), (1600, y - 19), (1742, y), (1600, y + 19), (330, y + 25)], fill=255)
    por(lam, ACO, 16)
    sulco, d = novo()
    d.polygon([(340, y - 5), (1560, y - 3), (1600, y), (1560, y + 3), (340, y + 5)], fill=255)
    logo.alpha_composite(chapado(sulco, (44, 52, 70), .8))
    cabo, d = novo()
    d.rounded_rectangle((120, y - 17, 300, y + 17), 10, fill=255)
    por(cabo, [(0, (20, 8, 8)), (.5, (110, 26, 24)), (1, (226, 110, 84))], 14)
    for x in range(138, 290, 24):
        d2 = ImageDraw.Draw(logo)
        d2.line((x, y + 17, x + 13, y - 17), fill=(214, 160, 66, 255), width=5)
    guarda, d = novo()
    d.polygon([(286, y - 40), (296, y - 112), (322, y - 136), (336, y - 106), (326, y - 40), (340, y), (326, y + 40),
               (336, y + 106), (322, y + 136), (296, y + 112), (286, y + 40), (278, y)], fill=255)
    d.ellipse((66, y - 36, 138, y + 36), fill=255)
    por(guarda, OURO, 16)
    gema, d = novo()
    d.ellipse((84, y - 18, 120, y + 18), fill=255)
    d.ellipse((293, y - 19, 325, y + 19), fill=255)
    por(gema, [(0, (40, 0, 4)), (.5, (186, 18, 30)), (.8, (255, 96, 84)), (1, (255, 236, 220))], 12, 6)

    # nome
    f = ImageFont.truetype(FONTES + "OLDENGL.TTF", 400)
    txt, d = novo()
    nome = "Kaleria"
    x = 985 - (sum(d.textlength(c, font=f) + 4 for c in nome) - 4) / 2
    for letra in nome:
        d.text((x, 452), letra, font=f, fill=255, anchor="ls")
        x += d.textlength(letra, font=f) + 4
    brilho = chapado(txt.filter(ImageFilter.GaussianBlur(34)), (255, 150, 40), .55)
    logo.alpha_composite(brilho)
    logo.alpha_composite(chapado(ImageChops.offset(contorno(txt, 26), 6, 12), (0, 0, 0), .75))
    logo.alpha_composite(chapado(contorno(txt, 24), (22, 12, 8)))
    por(txt, OURO, 18, 8, 1.06)

    # faixa HOSTSERVER
    cx, y0, y1 = 1000, 484, 584
    pontas, d = novo()
    for s in (-1, 1):
        d.polygon([(cx + s * 350, y0 + 20), (cx + s * 530, y0 + 20), (cx + s * 482, y0 + 66), (cx + s * 530, y1 + 18), (cx + s * 350, y1 + 18)], fill=255)
    verm = [(0, (30, 4, 8)), (.5, (126, 20, 26)), (1, (222, 88, 70))]
    por(pontas, verm, 12, 10, .72)
    faixa, d = novo()
    d.rectangle((cx - 420, y0, cx + 420, y1), fill=255)
    por(faixa, verm, 12, 10)
    d = ImageDraw.Draw(logo)
    for yy in (y0 + 10, y1 - 13):
        d.line((cx - 408, yy, cx + 408, yy), fill=(222, 168, 72, 255), width=4)
    f2 = ImageFont.truetype(FONTES + "FELIXTI.TTF", 74)
    letras, d = novo()
    larg = sum(d.textlength(c, font=f2) + 22 for c in "HOSTSERVER") - 22
    x = cx - larg / 2
    for c in "HOSTSERVER":
        d.text((x, (y0 + y1) / 2 - 1), c, font=f2, fill=255, anchor="lm", stroke_width=2)
        x += d.textlength(c, font=f2) + 22
    por(letras, OURO, 6, 6, 1.2)
    return logo.crop((30, 0, 1770, 620))


def moldura(d, x, y, w, h, fundo, claro=(62, 70, 92), escuro=(6, 8, 12)):
    d.rectangle((x - 2, y - 2, x + w + 1, y + h + 1), fill=escuro)
    d.rectangle((x - 1, y - 1, x + w, y + h), fill=claro)
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=fundo)


def fazer_painel(titulo, w=460, h=300):
    """Quadro com cantoneiras douradas e titulo, usado em todas as telas."""
    im = Image.new("RGBA", (w + 24, h + 24))
    som = Image.new("L", im.size)
    ImageDraw.Draw(som).rectangle((10, 14, w + 14, h + 18), fill=210)
    im.alpha_composite(chapado(som.filter(ImageFilter.GaussianBlur(6)), (0, 0, 0)))
    d = ImageDraw.Draw(im)
    x, y = 12, 12
    moldura(d, x, y, w, h, PAINEL)
    d.rectangle((x, y, x + w - 1, y + 35), fill=TITULO)
    d.line((x, y + 36, x + w - 1, y + 36), fill=(160, 120, 48))
    d.text((x + w // 2, y + 18), titulo, font=ImageFont.truetype(FONTES + "palab.ttf", 20), fill=(232, 188, 98), anchor="mm")
    for px, sx in ((x, 1), (x + w - 1, -1)):
        for py, sy in ((y, 1), (y + h - 1, -1)):
            d.line((px - sx, py - sy, px + 13 * sx, py - sy), fill=(201, 152, 62), width=2)
            d.line((px - sx, py - sy, px - sx, py + 13 * sy), fill=(201, 152, 62), width=2)
    return im


def botao(w, h, topo, base, borda, luz):
    im = Image.new("RGB", (w, h), (6, 8, 12))
    d = ImageDraw.Draw(im)
    d.rectangle((1, 1, w - 2, h - 2), fill=borda)
    for y in range(2, h - 2):
        t = (y - 2) / max(1, h - 5)
        d.line((2, y, w - 3, y), fill=tuple(int(a + (b - a) * t) for a, b in zip(topo, base)))
    d.line((2, 2, w - 3, 2), fill=luz)
    return im


ESTADOS = {
    "ouro": {"normal": ((216, 164, 72), (146, 96, 30), (96, 60, 18), (255, 226, 150)),
             "hover": ((240, 192, 98), (176, 120, 42), (120, 78, 24), (255, 242, 190)),
             "off": ((46, 47, 54), (34, 36, 44), (52, 54, 64), (62, 64, 74))},
    "pedra": {"normal": ((54, 61, 80), (36, 41, 54), (74, 84, 108), (92, 102, 128)),
              "hover": ((72, 82, 106), (48, 55, 72), (100, 112, 140), (126, 138, 168)),
              "off": ((34, 38, 50), (28, 32, 42), (46, 52, 66), (46, 52, 66)),
              "ativo": ((92, 70, 34), (58, 44, 24), (216, 164, 72), (240, 200, 110))}}
TEXTO = {"ouro": {"normal": (28, 14, 2), "hover": (40, 20, 2), "off": (107, 114, 133)},
         "pedra": {"normal": (223, 227, 236), "hover": (255, 227, 163), "off": (90, 97, 116), "ativo": (255, 227, 163)}}
# nome: (tipo, largura, altura, texto, tamanho da letra)
BOTOES = {"meusmundos": ("ouro", 400, 46, "Meus mundos", 21), "amigos": ("pedra", 400, 46, "Jogar com amigos", 21),
          "sair": ("pedra", 400, 46, "Sair", 21), "voltarmundo": ("ouro", 400, 46, "Voltar ao mundo", 21),
          "fecharmundo": ("pedra", 400, 46, "Salvar e fechar o mundo", 21), "convidar": ("pedra", 400, 46, "Chamar amigos", 21),
          "voltar": ("pedra", 130, 36, "Voltar", 16), "novo": ("pedra", 130, 36, "Novo", 16), "jogar": ("ouro", 130, 36, "Jogar", 16),
          "criar": ("ouro", 130, 36, "Criar", 16), "entrar": ("ouro", 130, 36, "Entrar", 16), "colar": ("pedra", 130, 36, "Colar", 16),
          "voc4": ("pedra", 204, 34, "Knight", 16), "voc3": ("pedra", 204, 34, "Paladin", 16),
          "voc1": ("pedra", 204, 34, "Sorcerer", 16), "voc2": ("pedra", 204, 34, "Druid", 16),
          "sexo1": ("pedra", 98, 34, "Masculino", 16), "sexo0": ("pedra", 98, 34, "Feminino", 16),
          "abrir": ("ouro", 130, 36, "Abrir", 16),
          "parar": ("pedra", 130, 36, "Parar", 16), "copiar": ("ouro", 130, 36, "Copiar código", 16),
          "liberar": ("ouro", 420, 36, "Liberar no Windows", 16),
          "atualizar": ("ouro", 400, 36, "Atualizar para nova versão", 16),
          "regras": ("pedra", 99, 36, "Regras", 16), "salvar": ("ouro", 130, 36, "Salvar", 16),
          "municao": ("pedra", 120, 34, "Munição infinita", 14), "soul": ("pedra", 120, 34, "Soul infinito", 14),
          "runas": ("pedra", 120, 34, "Runas infinitas", 14), "potions": ("pedra", 120, 34, "Potions infinitas", 14),
          "copiarlink": ("pedra", 130, 36, "Copiar link", 16),
          "soabrir": ("pedra", 504, 36, "Só abrir, sem entrar no jogo", 16),
          "padrao": ("pedra", 130, 36, "Voltar ao padrão", 16),
          "fora": ("pedra", 130, 36, "Outros países", 16)}
PAINEIS = {"mundos": "Meus mundos", "novomundo": "Novo mundo", "regras": "Regras do mundo", "cafe": "Um café pro dev", "codigo": "Entrar com código", "personagens": "Quem vai jogar?",
           "novopersonagem": "Novo personagem", "espera": "Só um instante",
           "amigos": "Jogar com amigos", "senha": "Este mundo tem senha", "convidar": "Chamar amigos", "controle": "Controle"}
TAMANHOS = {"mundos": (560, 342), "amigos": (560, 300), "novomundo": (560, 300), "regras": (560, 300), "convidar": (740, 410)}


def fazer_fonte(nome, arquivo, tam):
    """Fonte de imagem no formato do OTClient, com acentos (cp1252)."""
    f = ImageFont.truetype(FONTES + arquivo, tam)
    sobe, desce = f.getmetrics()
    cw, ch = tam * 2, sobe + desce
    folha = Image.new("L", (cw * 16, ch * 14))
    d = ImageDraw.Draw(folha)
    for c in range(33, 256):
        try:
            letra = bytes([c]).decode("cp1252")
        except UnicodeDecodeError:
            continue
        x0 = f.getbbox(letra)[0]
        d.text(((c - 32) % 16 * cw - x0, (c - 32) // 16 * ch), letra, font=f, fill=255)
    # tira o halo quase invisivel, que alargaria as letras
    im = Image.new("RGBA", folha.size, (255, 255, 255, 0))
    im.putalpha(folha.point(lambda v: 0 if v < 40 else min(255, int(v * 1.15))))
    pasta = os.path.join(AQUI, "cliente", "data", "fonts", "otfont")
    im.save(os.path.join(pasta, nome + ".png"))
    with open(os.path.join(pasta, nome + ".otfont"), "w", newline="\n") as a:
        a.write(f"Font\n  name: {nome}\n  texture: {nome}\n  height: {ch}\n  glyph-size: {cw} {ch}\n"
                f"  space-width: {max(3, round(f.getlength(' ')))}\n  spacing: 1 0\n")


def botao_lateral(txt, tipo, controle=False):
    """Botao do menu lateral, do tamanho do Store: solto em cima, apertado embaixo."""
    folha = Image.new("RGB", (108, 40))
    f = ImageFont.truetype(FONTES + "verdanab.ttf", 10)
    for i, e in enumerate(("normal", "hover")):
        b = botao(108, 20, *ESTADOS[tipo][e])
        d = ImageDraw.Draw(b)
        d.fontmode = "1"
        cor = TEXTO[tipo][e]
        x = (108 - 15 - d.textlength(txt, font=f)) // 2
        if controle:
            d.rounded_rectangle((x, 6, x + 11, 13), 3, fill=cor)
            d.point([(x + 3, 8), (x + 2, 9), (x + 3, 9), (x + 4, 9), (x + 3, 10), (x + 8, 8), (x + 9, 10)], fill=(8, 10, 14))
        for dx, tom in () if controle else ((5, tuple(int(c * .6 + 60 * .4) for c in cor)), (0, cor)):  # duas pessoas
            d.ellipse((x + dx + 1, 5, x + dx + 4, 8), fill=tom)
            d.rectangle((x + dx, 10, x + dx + 5, 14), fill=tom)
        if tipo == "pedra":
            d.text((x + 16, 4), txt, font=f, fill=(8, 10, 14))
        d.text((x + 15, 3), txt, font=f, fill=cor)
        folha.paste(b, (0, 20 * i))
    return folha


def main():
    saida = os.path.join(AQUI, "cliente", "data", "images", "hostserver")
    os.makedirs(saida, exist_ok=True)
    logo = fazer_logo()
    l = logo.resize((int(logo.width * 190 / logo.height), 190), Image.LANCZOS)
    l.save(os.path.join(saida, "logo.png"))
    print("logo", l.size)
    fazer_fonte("hostserver-grande", "palab.ttf", 19)
    fazer_fonte("hostserver-media", "verdanab.ttf", 13)
    # As telas em portugues ficam na pasta, e em ingles na subpasta "en"
    for pasta, t in ((saida, lambda x: x), (os.path.join(saida, "en"), textos.ARTE.__getitem__)):
        os.makedirs(pasta, exist_ok=True)
        for nome, titulo in PAINEIS.items():
            fazer_painel(t(titulo), *TAMANHOS.get(nome, (460, 300))).save(os.path.join(pasta, f"painel_{nome}.png"))
        for nome, (tipo, w, h, txt, tam) in BOTOES.items():
            for e, cores in ESTADOS[tipo].items():
                b = botao(w, h, *cores)
                d = ImageDraw.Draw(b)
                f = ImageFont.truetype(FONTES + "palab.ttf", tam)
                if tipo == "pedra":
                    d.text((w / 2, h / 2 + 1), t(txt), font=f, fill=(8, 10, 14), anchor="mm")
                d.text((w / 2, h / 2), t(txt), font=f, fill=TEXTO[tipo][e], anchor="mm")
                b.save(os.path.join(pasta, f"{nome}_{e}.png"))
        botao_lateral(t("Chamar amigos"), "pedra").save(os.path.join(pasta, "lateral_fechado.png"))
        botao_lateral(t("Controle"), "pedra", True).save(os.path.join(pasta, "lateral_controle.png"))
        botao_lateral(t("Mundo aberto"), "ouro").save(os.path.join(pasta, "lateral_aberto.png"))
    # QR do Pix: 4 pixels por quadradinho e a margem branca que os leitores exigem
    m = np.pad(np.array(pix.qr(pix.texto_pix())), 4)
    Image.fromarray(((1 - m) * 255).astype("uint8").repeat(4, 0).repeat(4, 1)).convert("RGB").save(os.path.join(saida, "pix.png"))
    textos.gerar()
    # icone: o K do logo em um escudo escuro
    ic = Image.new("RGBA", (256, 256))
    d = ImageDraw.Draw(ic)
    d.rounded_rectangle((6, 6, 250, 250), 40, fill=(22, 26, 35, 255), outline=(201, 152, 62, 255), width=9)
    m = Image.new("L", (256, 256))
    ImageDraw.Draw(m).text((128, 130), "K", font=ImageFont.truetype(FONTES + "OLDENGL.TTF", 215), fill=255, anchor="mm")
    ic.alpha_composite(metal(m, OURO, 9, 1.1))
    ic.save(os.path.join(AQUI, "Kaleria HostServer.ico"), sizes=[(16, 16), (32, 32), (48, 48), (256, 256)])
    # imagens do instalador
    for arq, w, h in (("lateral.bmp", 328, 628), ("canto.bmp", 110, 110)):
        fundo = Image.new("RGB", (w, h), TITULO)
        if h > w:
            arte = Image.open(os.path.join(AQUI, "cliente", "data", "images", "background.png")).convert("RGB")
            esc = h / arte.height
            arte = arte.resize((int(arte.width * esc), h), Image.LANCZOS)
            x = int(arte.width * .56)
            fundo = ImageEnhance.Brightness(arte.crop((x, 0, x + w, h))).enhance(.6)
            marca = logo.resize((w - 16, int((w - 16) * logo.height / logo.width)), Image.LANCZOS)
            fundo.paste(marca, (8, 60), marca)
        else:
            marca = ic.resize((w - 8, h - 8), Image.LANCZOS)
            fundo = Image.new("RGB", (w, h), (255, 255, 255))
            fundo.paste(marca, (4, 4), marca)
        fundo.save(os.path.join(AQUI, "instalador", arq))
    ic.resize((64, 64), Image.LANCZOS).save(os.path.join(AQUI, "cliente", "data", "images", "clienticon.png"))


if __name__ == "__main__":
    main()
