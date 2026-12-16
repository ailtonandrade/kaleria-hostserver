"""Joga com controle de Xbox ou PlayStation: le o controle e aperta teclas e mouse, so com o jogo na frente."""
import ctypes
import json
import math
import os
import threading
import time
from ctypes import wintypes as w

# Nomes internos dos botoes, pela posicao: sul = X do PlayStation e A do Xbox
PADRAO = {"l1": "f1", "l2": "f2", "r1": "f3", "r2": "f4", "oeste": "f5", "norte": "f6", "leste": "f7", "sul": "espaco",
          "cima": "f8", "direita": "f9", "baixo": "f10", "esquerda": "f11",
          "l3": "clique", "r3": "cliquedireito", "select": "esc", "start": "enter"}
TECLAS = {"espaco": 0x20, "enter": 0x0D, "esc": 0x1B, **{f"f{i}": 0x6F + i for i in range(1, 13)}}
MOUSE = {"clique": (0x0002, 0x0004), "cliquedireito": (0x0008, 0x0010)}
ACOES = {*TECLAS, *MOUSE, "nada"}
XINPUT = {"cima": 1, "baixo": 2, "esquerda": 4, "direita": 8, "start": 0x10, "select": 0x20, "l3": 0x40, "r3": 0x80,
          "l1": 0x100, "r1": 0x200, "sul": 0x1000, "leste": 0x2000, "oeste": 0x4000, "norte": 0x8000}
PS = ("oeste", "sul", "leste", "norte", "l1", "r1", "l2", "r2", "select", "start", "l3", "r3")
CIMA, BAIXO, ESQUERDA, DIREITA = 0x26, 0x28, 0x25, 0x27
# Oito direcoes, a partir da direita e no sentido do relogio. Na diagonal vao duas setas juntas, e o cliente junta as
# duas com a opcao smartWalk (o teclado numerico nao serve: ele ignora as diagonais com o Num Lock ligado)
PASSOS = ((DIREITA,), (DIREITA, BAIXO), (BAIXO,), (BAIXO, ESQUERDA), (ESQUERDA,), (ESQUERDA, CIMA), (CIMA,), (CIMA, DIREITA))
VELOCIDADE = 1300  # do mouse, em pixels por segundo com o analogico no fim


class _XPad(ctypes.Structure):
    _fields_ = [("pacote", w.DWORD), ("botoes", w.WORD), ("lt", ctypes.c_ubyte), ("rt", ctypes.c_ubyte),
                ("lx", ctypes.c_short), ("ly", ctypes.c_short), ("rx", ctypes.c_short), ("ry", ctypes.c_short)]


class _Joy(ctypes.Structure):
    _fields_ = [(c, w.DWORD) for c in ("tam", "flags", "x", "y", "z", "r", "u", "v", "botoes", "num", "pov", "r1", "r2")]


class _Caps(ctypes.Structure):
    _fields_ = [("mid", w.WORD), ("pid", w.WORD), ("nome", w.WCHAR * 32)] + \
               [(c, w.UINT) for c in ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax", "botoes", "pmin", "pmax", "rmin", "rmax",
                                      "umin", "umax", "vmin", "vmax", "caps", "maxeixos", "eixos", "maxbotoes")] + \
               [("reg", w.WCHAR * 32), ("oem", w.WCHAR * 260)]


class _Mouse(ctypes.Structure):
    _fields_ = [("dx", w.LONG), ("dy", w.LONG), ("dados", w.DWORD), ("flags", w.DWORD), ("hora", w.DWORD), ("extra", ctypes.c_size_t)]


class _Tecla(ctypes.Structure):
    _fields_ = [("vk", w.WORD), ("scan", w.WORD), ("flags", w.DWORD), ("hora", w.DWORD), ("extra", ctypes.c_size_t)]


class _Uniao(ctypes.Union):
    _fields_ = [("m", _Mouse), ("k", _Tecla)]


class _Entrada(ctypes.Structure):
    _fields_ = [("tipo", w.DWORD), ("u", _Uniao)]


user32, winmm = ctypes.windll.user32, ctypes.windll.winmm
user32.GetForegroundWindow.restype = w.HWND
user32.GetWindowThreadProcessId.argtypes = w.HWND, ctypes.POINTER(w.DWORD)
user32.GetClientRect.argtypes = w.HWND, ctypes.POINTER(w.RECT)
user32.ClientToScreen.argtypes = w.HWND, ctypes.POINTER(w.POINT)
user32.SendInput.argtypes = w.UINT, ctypes.POINTER(_Entrada), ctypes.c_int
try:
    xinput = ctypes.WinDLL("xinput1_4.dll")
except OSError:
    xinput = None


def achar():
    """Devolve (tipo, numero) do primeiro controle ligado, ou None."""
    if xinput:
        for i in range(4):
            if xinput.XInputGetState(i, ctypes.byref(_XPad())) == 0:
                return "xbox", i, None
    winmm.joyConfigChanged(0)  # sem isto o Windows nao ve o controle plugado depois de abrir o jogo
    for i in range(winmm.joyGetNumDevs()):
        c, j = _Caps(), _Joy(ctypes.sizeof(_Joy), 0xFF)
        if winmm.joyGetPosEx(i, ctypes.byref(j)) == 0 and winmm.joyGetDevCapsW(i, ctypes.byref(c), ctypes.sizeof(c)) == 0 \
                and c.botoes >= 10 and c.eixos >= 4:
            return "ps", i, c
    return None


def ler(qual):
    """Devolve (botoes apertados, analogico esquerdo, analogico direito), com os eixos de -1 a 1. None = desligou."""
    tipo, i, c = qual
    if tipo == "xbox":
        s = _XPad()
        if xinput.XInputGetState(i, ctypes.byref(s)):
            return None
        b = {n for n, bit in XINPUT.items() if s.botoes & bit}
        b |= {n for n, v in (("l2", s.lt), ("r2", s.rt)) if v > 60}
        return b, (s.lx / 32768, -s.ly / 32768), (s.rx / 32768, -s.ry / 32768)
    j = _Joy(ctypes.sizeof(_Joy), 0xFF)
    if winmm.joyGetPosEx(i, ctypes.byref(j)):
        return None
    b = {n for k, n in enumerate(PS) if j.botoes >> k & 1}
    if j.pov <= 35900:  # centesimos de grau, a partir de cima
        g = j.pov // 4500
        b |= {n for n, graus in (("cima", (7, 0, 1)), ("direita", (1, 2, 3)), ("baixo", (3, 4, 5)), ("esquerda", (5, 6, 7))) if g in graus}

    def eixo(v, a, z):
        return (v - a) / max(1, z - a) * 2 - 1
    return b, (eixo(j.x, c.xmin, c.xmax), eixo(j.y, c.ymin, c.ymax)), (eixo(j.z, c.zmin, c.zmax), eixo(j.r, c.rmin, c.rmax))


def passo(x, y, andando):
    """Analogico esquerdo -> setas apertadas. A fatia das diagonais e menor: andar na diagonal e mais lento no jogo."""
    if math.hypot(x, y) < (0.35 if andando else 0.5):
        return ()
    g = math.degrees(math.atan2(y, x)) % 360
    reto = round(g / 90) % 4
    fora = (g - reto * 90 + 180) % 360 - 180
    return PASSOS[reto * 2] if abs(fora) <= 30 else PASSOS[(reto * 2 + (1 if fora > 0 else -1)) % 8]


def rapidez(x, y):
    """Analogico direito -> velocidade do mouse. Devagar perto do centro, para mirar."""
    f = math.hypot(x, y)
    if f < 0.15:
        return 0.0, 0.0
    v = ((min(1, f) - 0.15) / 0.85) ** 2 * VELOCIDADE / f
    return x * v, y * v


class Controle:
    def __init__(self, arquivo):
        self.arquivo, self.mapa = arquivo, dict(PADRAO)
        self.tipo, self.botoes = "", set()
        self.tela = 0.0  # ate quando a tela de trocar botoes esta aberta
        self.presos, self.andando, self.resto = {}, (), [0.0, 0.0]
        try:
            with open(arquivo, encoding="utf-8") as f:
                self.mapa.update({b: a for b, a in json.load(f).items() if b in PADRAO and a in ACOES})
        except (OSError, ValueError, AttributeError, TypeError):
            pass

    def mudar(self, botao, acao):
        if botao in PADRAO and acao in ACOES:
            self.mapa[botao] = acao
        elif botao == "padrao":
            self.mapa = dict(PADRAO)
        else:
            return
        with open(self.arquivo + ".tmp", "w", encoding="utf-8") as f:
            json.dump(self.mapa, f)
        os.replace(self.arquivo + ".tmp", self.arquivo)

    def _tecla(self, vk, desce):
        e = _Entrada(1)
        e.u.k = _Tecla(vk, user32.MapVirtualKeyW(vk, 0), (0 if desce else 2) | (1 if vk in (CIMA, BAIXO, ESQUERDA, DIREITA) else 0), 0, 0)
        user32.SendInput(1, ctypes.byref(e), ctypes.sizeof(e))

    def _acao(self, acao, desce):
        if acao in TECLAS:
            self._tecla(TECLAS[acao], desce)
        elif acao in MOUSE:
            e = _Entrada(0)
            e.u.m = _Mouse(0, 0, 0, MOUSE[acao][0 if desce else 1], 0, 0)
            user32.SendInput(1, ctypes.byref(e), ctypes.sizeof(e))

    def soltar(self):
        for a in self.presos.values():
            self._acao(a, False)
        self.presos = {}
        self._andar(())

    def _andar(self, setas):
        for s in setas:
            if s not in self.andando:
                self._tecla(s, True)
        for s in self.andando:
            if s not in setas:
                self._tecla(s, False)
        self.andando = setas

    def aplicar(self, botoes, esquerdo, direito, janela, dt):
        novos = botoes - self.botoes
        self.botoes = botoes
        for b in [b for b in self.presos if b not in botoes]:
            self._acao(self.presos.pop(b), False)
        if not janela:
            return self.soltar()
        trocando = time.monotonic() < self.tela
        for b in novos:
            a = self.mapa[b]
            # Na tela de trocar botoes so os cliques valem, para nao gastar potion sem querer
            if a != "nada" and not (trocando and a not in MOUSE):
                self.presos[b] = a
                self._acao(a, True)
        self._andar(() if trocando else passo(*esquerdo, self.andando))
        vx, vy = rapidez(*direito)
        if vx or vy:
            self._mover(janela, vx * dt, vy * dt)

    def _mover(self, janela, dx, dy):
        r, o, m = w.RECT(), w.POINT(), w.POINT()
        user32.GetClientRect(janela, ctypes.byref(r))
        user32.ClientToScreen(janela, ctypes.byref(o))
        user32.GetCursorPos(ctypes.byref(m))
        x, y = self.resto[0] + dx, self.resto[1] + dy
        self.resto = [x - int(x), y - int(y)]
        user32.SetCursorPos(min(max(m.x + int(x), o.x), o.x + r.right - 1), min(max(m.y + int(y), o.y), o.y + r.bottom - 1))

    def _janela(self, pid):
        """A janela do jogo, se for ela que esta na frente."""
        j, p = user32.GetForegroundWindow(), w.DWORD()
        if j:
            user32.GetWindowThreadProcessId(j, ctypes.byref(p))
        return j if p.value == pid else None

    def rodar(self, pid):
        qual, antes = None, time.monotonic()
        while True:
            estado = ler(qual) if qual else None
            if not estado:
                self.soltar()
                self.botoes = set()
                qual = achar()
                self.tipo = qual[0] if qual else ""
                if not qual:
                    time.sleep(2)
                antes = time.monotonic()
                continue
            agora = time.monotonic()
            self.aplicar(*estado, self._janela(pid), min(0.05, agora - antes))
            antes = agora
            time.sleep(0.008)

    def ligar(self, pid):
        threading.Thread(target=self.rodar, args=(pid,), daemon=True).start()
