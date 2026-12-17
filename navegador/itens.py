"""Desenho dos itens em PNG, tirado dos graficos do proprio cliente. So com a biblioteca padrao."""
import json, lzma, os, re, struct, threading, zlib
from functools import lru_cache


def _campos(b):
    """Le os campos de uma mensagem protobuf: (numero, valor)."""
    i, n = 0, len(b)

    def v():
        nonlocal i
        r = s = 0
        while True:
            x = b[i]
            i += 1
            r |= (x & 127) << s
            if x < 128:
                return r
            s += 7
    while i < n:
        k = v()
        t = k & 7
        if t == 0:
            yield k >> 3, v()
        elif t == 2:
            m = v()
            yield k >> 3, b[i:i + m]
            i += m
        else:
            m = 4 if t == 5 else 8
            yield k >> 3, b[i:i + m]
            i += m


def _varints(b):
    r = s = 0
    for x in b:
        r |= (x & 127) << s
        s += 7
        if x < 128:
            yield r
            r = s = 0


def _bloco(t, d):
    return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))


class Itens:
    def __init__(self, pasta):
        self.pasta, self.itens, self.trava = pasta, {}, threading.Lock()
        # Mapa pronto da superficie (andares 0 a 7): um arquivo a cada 512 x 512 quadrados
        self.mapas = {tuple(map(int, m.groups())): m[0] for a in os.listdir(pasta) if (m := re.match(r"minimap-32-(\d+)-(\d+)-(\d+)-.*", a))}
        with open(os.path.join(pasta, "catalog-content.json")) as f:
            cat = json.load(f)
        self.folhas = sorted((e["firstspriteid"], e["lastspriteid"], e["spritetype"], e["file"]) for e in cat if e["type"] == "sprite")
        with open(os.path.join(pasta, next(e["file"] for e in cat if e["type"] == "appearances")), "rb") as f:
            for c, b in _campos(f.read()):
                if c != 1:
                    continue
                id_ = grupo = None
                for c2, v in _campos(b):
                    if c2 == 1:
                        id_ = v
                    elif c2 == 2 and grupo is None:
                        grupo = v
                for c3, v in _campos(grupo or b""):
                    if c3 != 3:
                        continue
                    d, sp = {}, []
                    for c4, w in _campos(v):
                        if c4 == 5:
                            sp += [w] if isinstance(w, int) else _varints(w)
                        elif c4 < 5:
                            d[c4] = w
                    self.itens[id_] = (d.get(1, 1), d.get(2, 1), sp)

    @lru_cache(maxsize=24)
    def _folha(self, arquivo):
        with open(os.path.join(self.pasta, arquivo), "rb") as f:
            b = f.read()
        i = 0
        while b[i] == 0:
            i += 1
        i += 5
        while b[i] & 128:
            i += 1
        i += 1
        p = b[i]
        i += 1
        filtro = {"id": lzma.FILTER_LZMA1, "lc": p % 9, "lp": p // 9 % 5, "pb": p // 45, "dict_size": struct.unpack("<I", b[i:i + 4])[0]}
        bmp = lzma.LZMADecompressor(lzma.FORMAT_RAW, filters=[filtro]).decompress(b[i + 12:])
        return bmp[struct.unpack("<I", bmp[10:14])[0]:]

    @lru_cache(maxsize=32)
    def mapa(self, x, y, z):
        """Pedaco do minimapa em PNG. x e y em blocos de 32 quadrados, como no nome do arquivo."""
        arq = self.mapas.get((x, y, z))
        if not arq:
            return None
        with self.trava:
            b = self._folha(arq)
        linhas = bytearray()
        for j in range(511, -1, -1):
            l = b[j * 2048:j * 2048 + 2048]
            t = bytearray(1536)
            t[0::3], t[1::3], t[2::3] = l[2::4], l[1::4], l[0::4]
            linhas += b"\0" + t
        return (b"\x89PNG\r\n\x1a\n" + _bloco(b"IHDR", struct.pack(">IIBBBBB", 512, 512, 8, 2, 0, 0, 0))
                + _bloco(b"IDAT", zlib.compress(bytes(linhas))) + _bloco(b"IEND", b""))

    @lru_cache(maxsize=4000)
    def png(self, id_, qtd=1):
        lx, ly, sp = self.itens.get(id_, (1, 1, ()))
        if not sp:
            return None
        n = 0
        if lx == 4 and ly == 2:  # empilhavel: o desenho muda com a quantidade
            n = max(0, qtd - 1) if qtd < 5 else 4 if qtd < 10 else 5 if qtd < 25 else 6 if qtd < 50 else 7
        s = sp[n % len(sp)]
        f = next((x for x in self.folhas if x[0] <= s <= x[1]), None)
        if not f:
            return None
        l, a = ((32, 32), (32, 64), (64, 32), (64, 64))[f[2]]
        with self.trava:
            dados = self._folha(f[3])
        k = s - f[0]
        x, y = k % (384 // l) * l, k // (384 // l) * a
        linhas = bytearray()
        for j in range(a):
            o = ((383 - y - j) * 384 + x) * 4
            t = bytearray(dados[o:o + l * 4])
            t[0::4], t[2::4] = t[2::4], t[0::4]
            linhas += b"\0" + t
        return (b"\x89PNG\r\n\x1a\n" + _bloco(b"IHDR", struct.pack(">IIBBBBB", l, a, 8, 6, 0, 0, 0))
                + _bloco(b"IDAT", zlib.compress(bytes(linhas))) + _bloco(b"IEND", b""))
