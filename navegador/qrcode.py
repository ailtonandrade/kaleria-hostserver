"""Gera QR code sem bibliotecas (versoes 1 a 9, correcao M). Usado no Pix e no endereco do celular."""
import struct
import zlib

EC = (0, 10, 16, 26, 18, 24, 16, 18, 22, 22)
BLOCOS = (0, 1, 1, 1, 2, 2, 4, 4, 4, 5)
TOTAL = (0, 26, 44, 70, 100, 134, 172, 196, 242, 292)


def _vezes(a, b):
    r = 0
    for i in range(7, -1, -1):
        r = r << 1 ^ (r >> 7) * 0x11D
        r ^= (b >> i & 1) * a
    return r


def _correcao(dados, n):
    g, raiz = [0] * (n - 1) + [1], 1
    for _ in range(n):
        for j in range(n):
            g[j] = _vezes(g[j], raiz) ^ (g[j + 1] if j + 1 < n else 0)
        raiz = _vezes(raiz, 2)
    r = [0] * n
    for b in dados:
        f = b ^ r.pop(0)
        r.append(0)
        r = [x ^ _vezes(c, f) for x, c in zip(r, g)]
    return r


def qr(texto):
    """Matriz de 0 e 1 (1 = preto), sem a margem."""
    d = texto.encode()
    v = next(v for v in range(1, 10) if len(d) + 2 <= TOTAL[v] - EC[v] * BLOCOS[v])
    cabe = TOTAL[v] - EC[v] * BLOCOS[v]
    bits = f"0100{len(d):08b}" + "".join(f"{b:08b}" for b in d) + "0000"
    cod = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    cod += [(0xEC, 0x11)[i % 2] for i in range(cabe - len(cod))]
    # divide em blocos (os ultimos podem ter 1 byte a mais) e intercala
    curto, longos = divmod(cabe, BLOCOS[v])
    blocos, k = [], 0
    for i in range(BLOCOS[v]):
        n = curto + (i >= BLOCOS[v] - longos)
        blocos.append(cod[k:k + n])
        k += n
    ecs = [_correcao(b, EC[v]) for b in blocos]
    final = [b[i] for i in range(curto + 1) for b in blocos if i < len(b)] + [e[i] for i in range(EC[v]) for e in ecs]

    t = v * 4 + 17
    m, fixo = [[0] * t for _ in range(t)], [[False] * t for _ in range(t)]

    def por(x, y, c):
        if 0 <= x < t and 0 <= y < t:
            m[y][x], fixo[y][x] = int(c), True
    for i in range(t):
        por(6, i, i % 2 == 0)
        por(i, 6, i % 2 == 0)
    for cx, cy in ((3, 3), (t - 4, 3), (3, t - 4)):
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                por(cx + dx, cy + dy, max(abs(dx), abs(dy)) not in (2, 4))
    alinha = [] if v == 1 else [6, 4 * v + 10] if v < 7 else [6, 2 * v + 8, 4 * v + 10]
    for a in alinha:
        for b in alinha:
            if (a, b) not in ((6, 6), (6, t - 7), (t - 7, 6)):
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        por(a + dx, b + dy, max(abs(dx), abs(dy)) != 1)

    def formato(mascara):
        r = mascara  # correcao M = 00
        for _ in range(10):
            r = r << 1 ^ (r >> 9) * 0x537
        f = (mascara << 10 | r) ^ 0x5412
        b = [f >> i & 1 for i in range(15)]
        for i in range(6):
            por(8, i, b[i])
        por(8, 7, b[6])
        por(8, 8, b[7])
        por(7, 8, b[8])
        for i in range(9, 15):
            por(14 - i, 8, b[i])
        for i in range(8):
            por(t - 1 - i, 8, b[i])
        for i in range(8, 15):
            por(8, t - 15 + i, b[i])
        por(8, t - 8, 1)
    formato(0)
    if v >= 7:
        r = v
        for _ in range(12):
            r = r << 1 ^ (r >> 11) * 0x1F25
        for i in range(18):
            c, a, b = (v << 12 | r) >> i & 1, t - 11 + i % 3, i // 3
            por(a, b, c)
            por(b, a, c)
    i = 0
    for dir_ in range(t - 1, 0, -2):
        if dir_ <= 6:
            dir_ -= 1
        for vert in range(t):
            for x in (dir_, dir_ - 1):
                y = t - 1 - vert if (dir_ + 1) & 2 == 0 else vert
                if not fixo[y][x] and i < len(final) * 8:
                    m[y][x] = final[i >> 3] >> (7 - (i & 7)) & 1
                    i += 1
    # mascara 0 (xadrez): qualquer uma das oito e valida para os leitores
    for y in range(t):
        for x in range(t):
            if not fixo[y][x]:
                m[y][x] ^= (x + y) % 2 == 0
    return m


def png(m, ponto=5, margem=4):
    """A matriz como imagem PNG, com a borda branca que os leitores exigem."""
    n = len(m) + 2 * margem
    claro = [0] * n
    linhas = [claro] * margem + [[0] * margem + l + [0] * margem for l in m] + [claro] * margem
    cru = b"".join((b"\0" + bytes(255 * (1 - c) for c in l for _ in range(ponto))) * ponto for l in linhas)

    def parte(nome, d):
        return struct.pack(">I", len(d)) + nome + d + struct.pack(">I", zlib.crc32(nome + d))
    return (b"\x89PNG\r\n\x1a\n" + parte(b"IHDR", struct.pack(">IIBBBBB", n * ponto, n * ponto, 8, 0, 0, 0, 0))
            + parte(b"IDAT", zlib.compress(cru, 9)) + parte(b"IEND", b""))
