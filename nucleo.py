"""Nucleo do Kaleria HostServer: mundos salvos, codigo de convite, login e copia de personagens."""
import base64
import ctypes
import hashlib
import hmac
import http.client
import ipaddress
import json
import os
import re
import secrets
import select
import shutil
import socket
import string
import struct
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RAIZ = os.path.dirname(os.path.abspath(__file__))
SEM_JANELA = 0x08000000
VERSAO = "0.5.7"  # montar.ps1 le daqui
REPOSITORIO = "ailtonandrade/kaleria-hostserver"
NOVIDADES = f"https://api.github.com/repos/{REPOSITORIO}/releases/latest"
BAIXAR_DE = f"https://github.com/{REPOSITORIO}/releases/download/"
PORTA_BANCO, PORTA_LOGIN, PORTA_JOGO, PORTA_BUSCA = 3399, 8088, 7172, 8089
PERGUNTA = b"KALERIA?1"
VOCACOES = ["None", "Sorcerer", "Druid", "Paladin", "Knight",
            "Master Sorcerer", "Elder Druid", "Royal Paladin", "Elite Knight"]
NOME_OK = re.compile(r"[A-Za-z][A-Za-z' ]{1,27}")
NOME_GM = "GM Kaleria"
LIMITE_PEDIDO = 20_000_000

# Regras que o dono escolhe para cada mundo: nome na tela -> (chaves do config.lua, normal e minimo, maximo).
REGRAS = {"xp": (("rateExp",), 1, 999), "loot": (("rateLoot",), 1, 999), "skill": (("rateSkill", "rateMagic"), 1, 999),
          "ataque": (("rateAttackSpeed",), 1, 5), "vida": (("rateHealthRegen",), 1, 99), "mana": (("rateManaRegen",), 1, 99),
          "ouro": ((), 0, 99999)}
# O que pode ser infinito: nome na tela -> chaves do config.lua que mandam gastar
INFINITOS = {"municao": ("removeWeaponAmmunition", "removeBeginningWeaponAmmunition"),
             "runas": ("removeChargesFromRunes",), "potions": ("removeChargesFromPotions",),
             "soul": ()}  # o servidor nao tem opcao para soul: quem enche e o script INICIO

# Script do servidor, gravado a cada abertura: na primeira entrada de um personagem criado neste mundo,
# poe na mochila o ouro inicial e, para o paladino, o quiver que o arco precisa (os outros itens vem do Canary).
INICIO = """-- Gerado pelo Kaleria HostServer (nucleo.py). Muda sozinho ao abrir um mundo.
local OURO, QUIVER, SOUL = %d, 35562, %s
local inicio = CreatureEvent("KaleriaInicio")

function inicio.onLogin(player)
	if player:getLastLoginSaved() ~= 0 then
		return true
	end
	-- Espera a mochila inicial chegar
	addEvent(function(id)
		local novo = Player(id)
		if not novo then
			return
		end
		local mochila = novo:getSlotItem(CONST_SLOT_BACKPACK)
		if mochila and novo:getVocation():getBaseId() == VOCATION.BASE_ID.PALADIN then
			mochila:addItem(QUIVER, 1)
		end
		if OURO > 0 then
			novo:addMoney(OURO)
		end
	end, 500, player:getId())
	return true
end

inicio:register()

-- Soul infinito: volta ao maximo a cada segundo
if SOUL then
	local soul = GlobalEvent("KaleriaSoul")
	function soul.onThink()
		for _, player in ipairs(Game.getPlayers()) do
			local falta = player:getMaxSoul() - player:getSoul()
			if falta > 0 then
				player:addSoul(falta)
			end
		end
		return true
	end
	soul:interval(1000)
	soul:register()
end
"""

# O /addskill original soma treino, e quem treina devagar (o GM nao tem vocacao) parava no meio: a conta passa do limite.
# Este grava o nivel direto: "100" deixa em 100, "+10" soma 10.
ADDSKILL = """-- Escrito pelo Kaleria HostServer ao abrir o mundo. Mudancas aqui se perdem.
local SKILLS = { fist = SKILL_FIST, club = SKILL_CLUB, sword = SKILL_SWORD, axe = SKILL_AXE, dist = SKILL_DISTANCE, shield = SKILL_SHIELD, fish = SKILL_FISHING }
local USO = "Use: /addskill name, skill, 100 (sets to 100) or +10 (adds 10).\\nSkills: level, magic, fist, club, sword, axe, distance, shielding, fishing"

local comando = TalkAction("/addskill")

function comando.onSay(player, words, param)
	logCommand(player, words, param)
	local partes = param:split(",")
	if #partes < 2 then
		player:sendTextMessage(MESSAGE_EVENT_ADVANCE, USO)
		return true
	end
	local alvo = Player(partes[1]:trim())
	if not alvo then
		player:sendCancelMessage("Player not found.")
		return true
	end

	local nome, valor = partes[2]:trim():lower(), (partes[3] or "+1"):trim()
	local numero = tonumber((valor:match("^%+?%s*(%d+)$")))
	local skill
	for comeco, id in pairs(SKILLS) do
		if nome:sub(1, #comeco) == comeco then
			skill = id
		end
	end
	local magia, level = nome:sub(1, 3) == "mag" or nome == "ml", nome:sub(1, 3) == "lev" or nome == "lvl"
	if not numero or not (skill or magia or level) then
		player:sendTextMessage(MESSAGE_EVENT_ADVANCE, USO)
		return true
	end

	local antes = level and alvo:getLevel() or magia and alvo:getBaseMagicLevel() or alvo:getSkillLevel(skill)
	local novo = valor:sub(1, 1) == "+" and antes + numero or numero
	if level then
		novo = math.max(1, math.min(novo, 10000))
		local falta = Game.getExperienceForLevel(novo) - alvo:getExperience()
		if falta > 0 then
			alvo:addExperience(falta, false)
		elseif falta < 0 then
			alvo:removeExperience(-falta, false)
		end
	elseif magia then
		novo = math.min(novo, 1000)
		alvo:setMagicLevel(novo)
	else
		novo = math.max(10, math.min(novo, 1000))
		alvo:setSkillLevel(skill, novo)
	end

	local texto = string.format("%s: %s %d -> %d", alvo:getName(), nome, antes, novo)
	player:sendTextMessage(MESSAGE_EVENT_ADVANCE, texto)
	if alvo:getId() ~= player:getId() then
		alvo:sendTextMessage(MESSAGE_EVENT_ADVANCE, texto)
	end
	return true
end

comando:separator(" ")
comando:groupType("god")
comando:register()
"""

# Tabelas copiadas junto com o personagem, e a coluna que aponta para ele.
# Ficam de fora casas, guilds, mortes causadas a outros jogadores e hirelings, que so existem no mundo de origem.
TABELAS = {
    "player_items": "player_id", "player_depotitems": "player_id", "player_inboxitems": "player_id",
    "player_rewards": "player_id", "player_stash": "player_id", "player_spells": "player_id",
    "player_storage": "player_id", "player_charms": "player_guid", "player_bosstiary": "player_id",
    "player_prey": "player_id", "player_taskhunt": "player_id", "player_wheeldata": "player_id",
    "player_deaths": "player_id",
}


class Erro(Exception):
    """Erro com mensagem pronta para mostrar ao jogador."""


# ---------------------------------------------------------------- utilidades

def ouvindo(porta):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", porta)) == 0


def raiz_curta():
    """O Windows limita caminhos a 260 letras; em pastas longas usamos uma letra de unidade virtual."""
    if len(RAIZ) < 100:
        return RAIZ
    r = subprocess.run(["subst"], capture_output=True, text=True, errors="replace", creationflags=SEM_JANELA)
    for linha in r.stdout.splitlines():
        unidade, _, alvo = linha.partition("\\: => ")
        if alvo.strip().rstrip("\\").lower() == RAIZ.lower():
            return unidade.strip() + "\\"
    for letra in "TUVWX":
        if not os.path.exists(letra + ":\\"):
            subprocess.run(["subst", letra + ":", RAIZ], check=True, creationflags=SEM_JANELA)
            return letra + ":\\"
    raise Erro("Não achei letra de unidade livre. Mova a pasta para um caminho curto, como C:\\Kaleria.")


def mysql_dir():
    for d in (os.path.join(RAIZ, "runtime", "mysql"), r"C:\Program Files\MySQL\MySQL Server 8.0"):
        if os.path.exists(os.path.join(d, "bin", "mysqld.exe")):
            return d
    raise Erro("Este PC não tem os arquivos do banco, então ele só pode entrar no mundo dos outros.")


def ips_locais():
    # So redes particulares: programas de banco e VPN criam adaptadores com endereco de internet
    try:
        todos = socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:  # PC sem rede nenhuma
        todos = []
    ips = [i for i in todos if ipaddress.ip_address(i).is_private and not i.startswith(("127.", "169.254."))]
    # Redes de casa primeiro; VPN e rede de empresa costumam ser 10.x
    return sorted(set(ips), key=lambda i: (not i.startswith("192.168."), i)) or ["127.0.0.1"]


def fazer_codigo(ip, segredo):
    t = base64.b32encode(socket.inet_aton(ip) + segredo).decode()
    return "-".join(t[i:i + 4] for i in range(0, 16, 4))


def ler_codigo(codigo):
    t = re.sub(r"[^A-Z2-7]", "", codigo.upper())
    if len(t) != 16:
        raise Erro("Código inválido. Ele tem 16 letras e números, como ABCD-EFGH-IJKL-MNOP.")
    b = base64.b32decode(t)
    return socket.inet_ntoa(b[:4]), b[4:]


def ajustar_login(texto):
    t = texto.strip().lower()
    t = t if "@" in t else t + "@local"
    if not re.fullmatch(r"[a-z0-9._-]{2,40}@[a-z0-9.-]{2,40}", t):
        raise Erro("Login inválido. Use só letras e números, sem espaço.")
    return t


class PrecisaSenha(Erro):
    pass


class Cheio(Erro):
    pass


# ---------------------------------------------------------------- banco

class Banco:
    def __init__(self, pasta):
        self.pasta = pasta
        self.proc = None
        arq = os.path.join(pasta, "senha.txt")
        self.senha = open(arq).read().strip() if os.path.exists(arq) else ""

    def _cliente(self, exe, *args, entrada="", usuario="otserv", senha=None):
        return subprocess.run(
            [os.path.join(mysql_dir(), "bin", exe), "--no-defaults", "--host=127.0.0.1", f"--port={PORTA_BANCO}",
             "--user=" + usuario, *args],
            input=entrada, capture_output=True, text=True, encoding="utf-8", timeout=120,
            env={**os.environ, "MYSQL_PWD": self.senha if senha is None else senha}, creationflags=SEM_JANELA)

    def sql(self, q):
        # No Windows a saida do mysql.exe as vezes se perde, sem erro, quando ha varios abertos. Para uma
        # consulta, vazio pareceria "nao existe": a marca no fim mostra que veio tudo, e ler de novo nao faz mal
        ler = q.lstrip()[:6].upper() == "SELECT"
        if ler:
            q = q.rstrip().rstrip(";") + ";\nSELECT 'FIM-DA-LISTA';"
        for _ in range(6):
            r = self._cliente("mysql.exe", "-N", "-B", "--default-character-set=utf8mb4", "otserv", entrada=q)
            if r.returncode:
                raise RuntimeError(r.stderr.strip())
            linhas = [linha.split("\t") for linha in r.stdout.splitlines()]
            if not ler:
                return linhas
            if linhas and linhas[-1] == ["FIM-DA-LISTA"]:
                return linhas[:-1]
        raise RuntimeError("O banco não respondeu.")

    def ligar(self):
        if ouvindo(PORTA_BANCO):
            raise Erro("Já existe um mundo aberto neste PC.")
        curta = raiz_curta()
        dados = os.path.join(curta, os.path.relpath(self.pasta, RAIZ), "banco")
        base = mysql_dir()
        if base.startswith(RAIZ):
            base = os.path.join(curta, os.path.relpath(base, RAIZ))
        cmd = [os.path.join(base, "bin", "mysqld.exe"), "--no-defaults", "--basedir=" + base, "--datadir=" + dados,
               f"--port={PORTA_BANCO}", "--bind-address=127.0.0.1", "--mysqlx=0", "--skip-log-bin",
               "--log-error=" + os.path.join(os.path.dirname(dados), "banco.log")]
        novo = not os.path.exists(os.path.join(self.pasta, "senha.txt"))
        if novo:
            subprocess.run(cmd + ["--initialize-insecure"], check=True, creationflags=SEM_JANELA, timeout=180)
        self.proc = subprocess.Popen(cmd, creationflags=SEM_JANELA, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        fim = time.time() + 60
        while not ouvindo(PORTA_BANCO):
            if self.proc.poll() is not None or time.time() > fim:
                raise Erro("O banco não ligou. Veja o arquivo banco.log na pasta do mundo.")
            time.sleep(0.5)
        if novo:
            self._preparar()

    def _preparar(self):
        senha = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(24))
        r = self._cliente("mysql.exe", usuario="root", senha="", entrada=f"""
            CREATE DATABASE otserv CHARACTER SET utf8mb4;
            CREATE USER 'otserv'@'localhost' IDENTIFIED WITH mysql_native_password BY '{senha}';
            GRANT ALL ON otserv.* TO 'otserv'@'localhost';
            ALTER USER 'root'@'localhost' IDENTIFIED BY '{senha}';""")
        if r.returncode:
            raise RuntimeError(r.stderr)
        self.senha = senha
        with open(os.path.join(RAIZ, "servidor", "schema.sql"), encoding="utf-8") as f:
            self.sql(f.read())
        # O modelo vem com a conta de administrador god/god; troca por senha aleatoria
        self.sql(f"UPDATE accounts SET email='admin@local', password=SHA1('{secrets.token_hex(16)}') WHERE id=1;")
        # Gravado por ultimo: e o sinal de que o mundo ficou pronto
        with open(os.path.join(self.pasta, "senha.txt"), "w") as f:
            f.write(senha)

    def desligar(self):
        self._cliente("mysqladmin.exe", "shutdown", usuario="root")
        fim = time.time() + 60
        while ouvindo(PORTA_BANCO) and time.time() < fim:
            time.sleep(0.5)
        if self.proc:
            self.proc.wait(60)


def texto(s):
    """Texto vai em hexadecimal para o SQL, entao nao ha como injetar comando."""
    return f"CONVERT(0x{s.encode().hex()} USING utf8mb4)" if s else "''"


# ---------------------------------------------------------------- personagens

def _colunas(banco):
    r = {}
    for tabela, coluna, tipo in banco.sql(
            "SELECT table_name, column_name, data_type FROM information_schema.columns "
            "WHERE table_schema='otserv' ORDER BY table_name, ordinal_position;"):
        r.setdefault(tabela, {})[coluna] = tipo
    return r


def _ler(banco, tabela, colunas, onde):
    campos = ", ".join(f"`{c}`" if t.endswith("int") else f"CONCAT('x', HEX(`{c}`))" for c, t in colunas.items())
    saida = []
    for linha in banco.sql(f"SELECT {campos} FROM `{tabela}` WHERE {onde};"):
        reg = {}
        for (c, t), v in zip(colunas.items(), linha):
            reg[c] = None if v == "NULL" else int(v) if t.endswith("int") else v
        saida.append(reg)
    return saida


def fichas(banco, conta):
    """Resumo dos personagens de uma conta, para mostrar na tela."""
    return [{"nome": l[0], "level": int(l[1]), "voc": int(l[2])} for l in banco.sql(
        f"SELECT name, level, vocation FROM players WHERE account_id = {int(conta)} AND deletion = 0 "
        "AND name NOT LIKE '% Sample' ORDER BY lastlogin DESC, name;")]


def exportar(banco, nome):
    cols = _colunas(banco)
    achado = _ler(banco, "players", cols["players"], f"name = {texto(nome)}")
    if not achado:
        raise Erro("Personagem não encontrado.")
    pid = achado[0]["id"]
    prefixo = f"player.{pid}."
    return {
        "formato": 1, "nome": nome, "jogador": achado[0],
        "tabelas": {t: _ler(banco, t, cols[t], f"`{k}` = {pid}") for t, k in TABELAS.items() if t in cols},
        "kv": [[bytes.fromhex(a).decode()[len(prefixo):], int(b), c] for a, b, c in banco.sql(
            f"SELECT HEX(key_name), timestamp, HEX(value) FROM kv_store WHERE key_name LIKE '{prefixo}%';")],
    }


def _valor(tipo, v):
    if v is None:
        return "NULL"
    if tipo.endswith("int"):
        return str(int(v))
    if not isinstance(v, str) or not v.startswith("x"):
        raise ValueError("valor")
    h = bytes.fromhex(v[1:]).hex()
    if not h:
        return "''"
    return "0x" + h if "blob" in tipo else f"CONVERT(0x{h} USING utf8mb4)"


def importar(banco, dados, conta):
    """Copia o personagem para a conta. Devolve o nome que ele ganhou neste mundo."""
    try:
        if dados["formato"] != 1:
            raise Erro("Este personagem veio de uma versão diferente do launcher.")
        nome = str(dados["nome"])
        if not NOME_OK.fullmatch(nome):
            raise Erro("Nome de personagem inválido.")
        dono = banco.sql(f"SELECT account_id FROM players WHERE name = {texto(nome)};")
        if dono and int(dono[0][0]) == conta:
            return nome  # ja veio antes: vale o progresso que ele tem neste mundo
        base, n = nome, 0
        while dono:
            n += 1
            nome = base[:24] + " " + "I" * (n + 1)
            if n > 3:
                raise Erro("Já existem personagens demais com esse nome neste mundo.")
            dono = banco.sql(f"SELECT account_id FROM players WHERE name = {texto(nome)};")
            if dono and int(dono[0][0]) == conta:
                return nome

        cols = _colunas(banco)
        # Vai tudo, ate a posicao (o mapa e o mesmo; se o lugar estiver ocupado, o servidor usa o templo).
        # So muda o que liga o personagem a conta, e ele nunca chega como administrador
        fixo = {"name": "x" + nome.encode().hex(), "group_id": 1, "account_id": conta, "deletion": 0, "lastip": 0, "save": 1}
        jog = {c: v for c, v in {**dados["jogador"], **fixo}.items() if c in cols["players"] and c != "id"}
        cmds = ["START TRANSACTION;",
                "INSERT INTO players (%s) VALUES (%s);" % (
                    ", ".join(f"`{c}`" for c in jog), ", ".join(_valor(cols["players"][c], v) for c, v in jog.items())),
                "SET @pid = LAST_INSERT_ID();"]
        for t, chave in TABELAS.items():
            linhas = dados["tabelas"].get(t) or []
            if not linhas or t not in cols:
                continue
            usadas = [c for c in cols[t] if c in linhas[0]]
            if chave not in usadas:
                raise ValueError("chave")
            for i in range(0, len(linhas), 200):
                vals = ", ".join("(" + ", ".join("@pid" if c == chave else _valor(cols[t][c], l[c]) for c in usadas) + ")"
                                 for l in linhas[i:i + 200])
                cmds.append(f"INSERT INTO `{t}` ({', '.join(f'`{c}`' for c in usadas)}) VALUES {vals};")
        for sufixo, quando, valor in dados["kv"]:
            cmds.append(f"INSERT INTO kv_store (key_name, timestamp, value) VALUES "
                        f"(CONCAT('player.', @pid, '.', {texto(str(sufixo))}), {int(quando)}, {_valor('blob', 'x' + valor)});")
        cmds.append("COMMIT;")
    except (KeyError, ValueError, TypeError, AttributeError, IndexError):
        raise Erro("O arquivo do personagem está corrompido.")
    banco.sql("\n".join(cmds))
    return nome


def criar_personagem(banco, conta, nome, vocacao, sexo=1):
    nome = " ".join(p.capitalize() for p in str(nome).split())
    if not NOME_OK.fullmatch(nome) or nome.lower() in ("god", "admin") or nome.lower().startswith("gm "):
        raise Erro("Nome inválido. Use só letras e espaço, de 2 a 28 letras.")
    if int(vocacao) not in (1, 2, 3, 4):
        raise Erro("Vocação inválida.")
    homem = int(sexo) != 0
    if banco.sql(f"SELECT 1 FROM players WHERE name = {texto(nome)};"):
        raise Erro("Já existe um personagem com esse nome neste mundo.")
    banco.sql("INSERT INTO players (name, group_id, account_id, level, vocation, health, healthmax, experience, lookbody, "
              "lookfeet, lookhead, looklegs, looktype, maglevel, mana, manamax, manaspent, town_id, conditions, cap, sex) "
              f"VALUES ({texto(nome)}, 1, {int(conta)}, 8, {int(vocacao)}, 185, 185, 4200, 113, 115, 95, 39, "
              f"{128 if homem else 136}, 0, 90, 90, 0, 8, '', 470, {1 if homem else 0});")
    return nome


# ---------------------------------------------------------------- servico de login e convite

def _conferir_conta(banco, email, senha):
    """Devolve o id da conta, None se nao existir, ou False se a senha estiver errada."""
    r = banco.sql(f"SELECT id, password FROM accounts WHERE email = {texto(email)} LIMIT 1;")
    if not r:
        return None
    return int(r[0][0]) if hmac.compare_digest(r[0][1].lower(), hashlib.sha1(senha.encode()).hexdigest()) else False


def _resposta_login(mundo, email, senha, ip):
    conta = _conferir_conta(mundo.banco, email, senha)
    if not conta:
        return {"errorCode": 3, "errorMessage": "Login ou senha incorretos."}
    chars = mundo.banco.sql(
        "SELECT name, level, vocation, sex, looktype, lookhead, lookbody, looklegs, lookfeet, lookaddons FROM players "
        f"WHERE account_id = {conta} AND deletion = 0 AND name NOT LIKE '% Sample' ORDER BY lastlogin DESC, name;")
    w = {"id": 0, "name": mundo.nome, "previewstate": 0, "location": "BRA", "pvptype": 0,
         "anticheatprotection": False, "istournamentworld": False, "restrictedstore": False, "currenttournamentphase": 2}
    for s in ("", "protected", "unprotected"):
        w["externaladdress" + s], w["externalport" + s] = ip, PORTA_JOGO
    lista = [{"worldid": 0, "name": c[0], "level": int(c[1]),
              "vocation": VOCACOES[int(c[2])] if int(c[2]) < len(VOCACOES) else "", "ismale": c[3] == "1",
              "tutorial": False, "outfitid": int(c[4]), "headcolor": int(c[5]), "torsocolor": int(c[6]),
              "legscolor": int(c[7]), "detailcolor": int(c[8]), "addonsflags": int(c[9]), "ishidden": False,
              "istournamentparticipant": False, "ismaincharacter": i == 0, "dailyrewardstate": 0,
              "remainingdailytournamentplaytime": 0} for i, c in enumerate(chars)]
    return {"session": {"sessionkey": email + "\n" + senha, "lastlogintime": 0, "ispremium": True,
                        "premiumuntil": int(time.time()) + 365 * 86400, "status": "active", "returnernotification": False,
                        "showrewardnews": False, "isreturner": False, "fpstracking": False, "optiontracking": False,
                        "tournamentticketpurchasestate": 0, "emailcoderequest": False},
            "playdata": {"worlds": [w], "characters": lista}}


def _prova(hash_senha, desafio, ip):
    return hmac.new(hash_senha.lower().encode(), f"{desafio}|{ip}".encode(), hashlib.sha256).hexdigest()


def _resposta_provar(mundo, d, ip):
    """Prova ao jogador que este e mesmo o mundo onde ele tem conta, antes de ele mandar a senha.
    O IP entra na conta: outro PC nao consegue repassar a nossa prova como se fosse dele."""
    email, desafio = ajustar_login(str(d.get("login", ""))), str(d.get("desafio", ""))
    if not re.fullmatch(r"[0-9a-f]{32}", desafio):
        raise Erro("Identidade inválida.")
    mundo.so_dono(email)
    r = mundo.banco.sql(f"SELECT password FROM accounts WHERE email = {texto(email)} LIMIT 1;")
    return {"ok": True, "id": mundo.id, "prova": _prova(r[0][0], desafio, ip) if r else ""}


def _resposta_entrar(mundo, d):
    email, senha = ajustar_login(str(d.get("login", ""))), str(d.get("senha", ""))
    if not re.fullmatch(r"[!-~]{4,40}", senha):
        raise Erro("Identidade inválida.")
    mundo.so_dono(email)
    # Ninguem registra ou usa pela rede a conta do dono sem a senha dela, nem a do GM de jeito nenhum
    if email == mundo.gm or email == mundo.dono and not hmac.compare_digest(senha.encode(), mundo.senha_dono.encode()):
        raise Erro("Identidade inválida.")
    # Entra quem tem o convite, quem sabe a senha do mundo (se houver) ou quem ja jogou aqui antes
    convite = hmac.compare_digest(str(d.get("segredo", "")).encode(), mundo.segredo.hex().encode())
    if not convite and not _conferir_conta(mundo.banco, email, senha):
        if d.get("segredo"):
            raise Erro("Esse código não vale mais. Peça o código atual para quem está hospedando.")
        if mundo.senha and not hmac.compare_digest(str(d.get("chave", "")).encode(), mundo.senha.encode()):
            time.sleep(1)  # atrapalha quem tenta adivinhar
            return {"erro": "Senha errada." if d.get("chave") else "Este mundo tem senha.", "precisaSenha": True}
    mundo.conferir_vaga(email)
    with mundo.trava:
        conta = _conferir_conta(mundo.banco, email, senha)
        if conta is False:
            raise Erro("Esse jogador já existe neste mundo, vindo de outro PC.")
        nova = str(d.get("nova", ""))
        if conta and re.fullmatch(r"[0-9a-f]{24}", nova):  # conta antiga, com senha repetida em varios mundos
            mundo.banco.sql(f"UPDATE accounts SET password = '{hashlib.sha1(nova.encode()).hexdigest()}' WHERE id = {conta};")
        if d.get("olhar"):
            return {"ok": True, "id": mundo.id, "mundo": mundo.nome, "personagens": fichas(mundo.banco, conta) if conta else []}
        criada = conta is None
        if criada:
            if not (d.get("personagem") or d.get("novo")):
                raise Erro("Você ainda não tem personagem neste mundo. Crie um ou leve o seu.")
            mundo.banco.sql(f"INSERT INTO accounts (name, email, password, type) VALUES ('u{secrets.token_hex(8)}', "
                            f"{texto(email)}, '{hashlib.sha1(senha.encode()).hexdigest()}', 1);")
            conta = _conferir_conta(mundo.banco, email, senha)
        try:
            if d.get("personagem"):
                nome = importar(mundo.banco, d["personagem"], conta)
            elif d.get("novo"):
                nome = criar_personagem(mundo.banco, conta, d["novo"].get("nome", ""), d["novo"].get("vocacao", 0),
                                         d["novo"].get("sexo", 1))
            else:
                nome = None
        except Exception:
            if criada:
                mundo.banco.sql(f"DELETE FROM accounts WHERE id = {conta};")
            raise
        return {"ok": True, "id": mundo.id, "mundo": mundo.nome, "nome": nome, "personagens": fichas(mundo.banco, conta)}


def _fazer_handler(mundo):
    class H(BaseHTTPRequestHandler):
        timeout = 30

        def log_message(self, *a):
            pass

        def do_POST(self):
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if not 0 < n <= (LIMITE_PEDIDO if self.path == "/entrar" else 10_000):
                    return self.send_error(413)
                d = json.loads(self.rfile.read(n))
                if self.path == "/ola":
                    r = mundo.cartaz() if mundo.publico else {"fechado": True}
                elif self.path == "/provar":
                    r = _resposta_provar(mundo, d, self.connection.getsockname()[0])
                elif self.path == "/entrar":
                    r = _resposta_entrar(mundo, d)
                elif d.get("type") == "login":
                    if not mundo.publico and ajustar_login(str(d.get("email", ""))) not in (mundo.dono, mundo.gm):
                        return self.send_error(403)
                    try:
                        mundo.conferir_vaga(ajustar_login(str(d.get("email", ""))))
                    except Erro as e:
                        raise Cheio(str(e))
                    # Devolve o mesmo IP que o cliente usou, entao vale para este PC e para a rede
                    r = _resposta_login(mundo, str(d.get("email", "")), str(d.get("password", "")),
                                        self.connection.getsockname()[0])
                else:
                    r = {"errorCode": 2, "errorMessage": "Pedido nao suportado."}
            except Cheio as e:
                r = {"errorCode": 3, "errorMessage": str(e)}
            except Erro as e:
                r = {"erro": str(e)}
            except (ValueError, AttributeError):
                return self.send_error(400)
            except Exception as e:
                mundo.avisar("Erro no login: " + str(e)[:200])
                r = {"errorCode": 1, "errorMessage": "Erro interno no login.", "erro": "Erro interno no mundo do host."}
            b = json.dumps(r).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
    return H


def _pedir(ip, caminho, corpo, espera):
    req = urllib.request.Request(f"http://{ip}:{PORTA_LOGIN}{caminho}", json.dumps(corpo).encode(),
                                 {"Content-Type": "application/json"})
    # Sem proxy: o endereco e da rede local
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=espera) as f:
        return json.load(f)


SEM_MUNDO = ("Não achei o mundo.\n\nEle está aberto? Vocês estão na mesma rede?\n"
             "O host já clicou em Liberar no Windows?")


def escolher_senha(ip, login, senhas, antiga):
    """Descobre qual senha usar neste mundo sem mandar nenhuma. senhas: funcao id -> senhas ja usadas nele.
    Devolve (id, senha, nova, conta existe). nova so vem quando a conta ainda usa a senha antiga, igual em todos os mundos."""
    desafio = secrets.token_hex(16)
    try:
        r = _pedir(ip, "/provar", {"login": login, "desafio": desafio}, 60)
    except (urllib.error.URLError, OSError, ValueError):
        raise Erro(SEM_MUNDO)
    if r.get("erro"):
        raise Erro(r["erro"])
    if not r.get("ok"):
        raise Erro("Este mundo usa uma versão antiga do jogo. Peça para o host atualizar.")
    id_, prova = str(r.get("id", "")), str(r.get("prova", ""))
    if not prova:
        return id_, secrets.token_hex(12), "", False
    for s in (*senhas(id_), antiga):
        if hmac.compare_digest(_prova(hashlib.sha1(s.encode()).hexdigest(), desafio, ip).encode(), prova.encode()):
            return id_, s, secrets.token_hex(12) if s == antiga else "", True
    raise Erro("Esse jogador já existe neste mundo, vindo de outro PC.")


def entrar(ip, login, senha, segredo="", chave="", personagem=None, novo=None, olhar=False, nova=""):
    """Usado por quem entra: pede acesso ao mundo do host."""
    corpo = {"segredo": segredo, "chave": chave, "login": login, "senha": senha, "olhar": olhar, "nova": nova}
    if personagem:
        corpo["personagem"] = personagem
    if novo:
        corpo["novo"] = novo
    try:
        r = _pedir(ip, "/entrar", corpo, 60)
    except (urllib.error.URLError, OSError, ValueError):
        raise Erro(SEM_MUNDO)
    if r.get("precisaSenha"):
        raise PrecisaSenha(r["erro"])
    if r.get("erro"):
        raise Erro(r["erro"])
    return r


def _cartaz_valido(d, ip):
    try:
        if re.fullmatch(r"[0-9a-f]{16}", d["id"]):
            return {"id": d["id"], "nome": str(d["nome"])[:30], "jogadores": int(d["jogadores"]),
                    "maximo": int(d["maximo"]), "trancado": bool(d["trancado"]), "ip": ip}
    except (KeyError, TypeError, ValueError):
        pass


def procurar(conhecidos=()):
    """Pergunta na rede local quem esta com mundo aberto. Tenta tambem direto nos enderecos ja conhecidos."""
    achados, socks = {}, []
    for ip in ips_locais():
        try:
            k = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            k.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            k.bind((ip, 0))
            k.setblocking(False)
            for alvo in ("255.255.255.255", ip.rsplit(".", 1)[0] + ".255"):
                k.sendto(PERGUNTA, (alvo, PORTA_BUSCA))
            socks.append(k)
        except OSError:
            continue

    def direto(ip):
        try:
            d = _cartaz_valido(_pedir(ip, "/ola", {"ola": 1}, 1.5), ip)
            if d:
                achados.setdefault(d["id"], d)
        except (urllib.error.URLError, OSError, ValueError):
            pass
    fios = [threading.Thread(target=direto, args=(ip,), daemon=True) for ip in set(conhecidos)]
    for t in fios:
        t.start()
    fim = time.time() + 1.2
    while time.time() < fim and socks:
        for k in select.select(socks, [], [], 0.2)[0]:
            try:
                dados, quem = k.recvfrom(2048)
                d = _cartaz_valido(json.loads(dados), quem[0])
                if d:
                    achados[d["id"]] = d
            except (OSError, ValueError):
                continue
    for t in fios:
        t.join(2)
    for k in socks:
        k.close()
    return dict(achados)


# ---------------------------------------------------------------- mundos

def pasta_mundos():
    p = os.path.join(RAIZ, "mundos")
    os.makedirs(p, exist_ok=True)
    return p


def listar_mundos():
    return sorted(d for d in os.listdir(pasta_mundos()) if os.path.exists(os.path.join(pasta_mundos(), d, "senha.txt")))


def ler_regras(d):
    """Aceita so regras conhecidas, dentro do limite. O que faltar fica no normal."""
    d, r = d if isinstance(d, dict) else {}, {}
    for nome, (_, minimo, maximo) in REGRAS.items():
        try:
            r[nome] = min(maximo, max(minimo, int(d.get(nome, minimo))))
        except (TypeError, ValueError):
            r[nome] = minimo
    return {**r, **{nome: d.get(nome) is True for nome in INFINITOS}}


def mudar_regras(nome, regras):
    """Vale na proxima vez que o mundo abrir."""
    ficha = ficha_mundo(nome)
    if not ficha:
        raise Erro("Não achei esse mundo.")
    _gravar_ficha(nome, {**ficha, "regras": ler_regras(regras)})


def _gravar_ficha(nome, ficha):
    arq = os.path.join(pasta_mundos(), nome, "mundo.json")
    with open(arq + ".tmp", "w", encoding="utf-8") as f:
        json.dump(ficha, f)
    os.replace(arq + ".tmp", arq)


def ficha_mundo(nome):
    """Identidade fixa e senha opcional de um mundo salvo."""
    try:
        with open(os.path.join(pasta_mundos(), nome, "mundo.json"), encoding="utf-8") as f:
            d = json.load(f)
        return {"id": str(d["id"]), "senha": str(d["senha"]), "maximo": int(d.get("maximo", 0)), "fechado": bool(d.get("fechado")),
                "regras": ler_regras(d.get("regras"))}
    except (OSError, ValueError, KeyError):
        return None


def rede_liberada():
    """So consulta se a permissao criada pelo botao Liberar no Windows existe."""
    r = subprocess.run(["netsh", "advfirewall", "firewall", "show", "rule", "name=Kaleria HostServer"],
                       creationflags=SEM_JANELA, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
    # A permissao feita antes da 0.4.0 nao tem a porta do celular: pede de novo
    return r.returncode == 0 and b"8450" in r.stdout


def _pedir_fim(pid, sinal):
    """Pede ao servidor para salvar e fechar. Sinal 0 = Ctrl+C, 1 = Ctrl+Break."""
    subprocess.run([sys.executable, "-I", os.path.abspath(__file__), "--fim", str(pid), str(sinal)],
                   creationflags=SEM_JANELA, timeout=20)


class Mundo:
    def __init__(self, nome, avisar=print, ao_salvar=None, dono="", regras=None, senhas=None):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ]{0,28}", nome) or nome != nome.strip():
            raise Erro("Nome de mundo inválido. Use só letras sem acento, números e espaço.")
        self.nome, self.avisar, self.ao_salvar = nome, avisar, ao_salvar
        self.pasta = os.path.join(pasta_mundos(), nome)
        self.dono, self.publico, self.senha, self.id, self.maximo = dono, False, "", "", 0
        self.gm = "gm" + dono
        self.fechado = False  # o dono clicou em Parar: nao abre sozinho na rede da proxima vez
        self.senhas = senhas  # funcao id -> (senha do dono, senha do GM) deste mundo
        self.segredo = secrets.token_bytes(6)
        self.regras = ler_regras(regras)
        self.busca, self._contagem = None, (0, set())
        self.trava = threading.Lock()
        self.http = self.canary = self.banco = None

    def abrir_banco(self):
        if not os.path.exists(os.path.join(self.pasta, "senha.txt")) and os.path.isdir(self.pasta):
            shutil.rmtree(self.pasta)  # criacao interrompida: nunca chegou a ser um mundo
        os.makedirs(self.pasta, exist_ok=True)
        self.banco = Banco(self.pasta)
        self.banco.ligar()

    def hospedar(self):
        if ouvindo(PORTA_LOGIN):
            raise Erro("Já existe um mundo aberto neste PC.")
        self._fechar_abandonado()
        try:
            self.avisar("Abrindo o mundo salvo...")
            self.abrir_banco()
            ficha = ficha_mundo(self.nome)
            if not ficha:
                ficha = {"id": secrets.token_hex(8), "senha": "", "maximo": 0, "regras": self.regras}
            self.id, self.senha, self.maximo, self.regras = ficha["id"], ficha["senha"], ficha["maximo"], ficha["regras"]
            self.fechado = ficha.get("fechado", False)
            self._anotar()
            self.senha_dono, self.senha_gm = self.senhas(self.id)
            # As duas contas sao deste PC: ao abrir, passam a usar as senhas que so valem aqui
            for email, senha in ((self.dono, self.senha_dono), (self.gm, self.senha_gm)):
                self.banco.sql(f"UPDATE accounts SET password = '{hashlib.sha1(senha.encode()).hexdigest()}' WHERE email = {texto(email)};")
            self._configurar()
            self.avisar("Carregando o mapa...")
            pasta = os.path.join(raiz_curta(), "servidor")
            # O servidor herda de nos se Ctrl+C e ignorado; garante que ele vai ouvir o pedido de salvar
            ctypes.windll.kernel32.SetConsoleCtrlHandler(None, False)
            with open(os.path.join(self.pasta, "servidor.log"), "w") as log:
                self.canary = subprocess.Popen([os.path.join(pasta, "canary.exe")], cwd=pasta, creationflags=SEM_JANELA,
                                               stdin=subprocess.DEVNULL, stdout=log, stderr=log)
            with open(os.path.join(pasta_mundos(), "aberto.json"), "w") as f:
                json.dump({"mundo": self.nome, "pid": self.canary.pid}, f)
            fim = time.time() + 600
            while not ouvindo(PORTA_JOGO):
                if self.canary.poll() is not None or time.time() > fim:
                    raise Erro("O servidor fechou sozinho. Veja o servidor.log na pasta do mundo.")
                time.sleep(1)
            self.http = ThreadingHTTPServer(("0.0.0.0", PORTA_LOGIN), _fazer_handler(self))
            threading.Thread(target=self.http.serve_forever, daemon=True).start()
            self._anunciar()
        except BaseException:
            self.fechar()
            raise

    def _fechar_abandonado(self):
        """Se o programa morreu com um mundo aberto, o servidor continua ligado sem dono: salva e fecha ele."""
        if not (ouvindo(PORTA_JOGO) or ouvindo(PORTA_BANCO)):
            return
        try:
            with open(os.path.join(pasta_mundos(), "aberto.json")) as f:
                d = json.load(f)
            self.avisar("Fechando um mundo que ficou aberto...")
            if ouvindo(PORTA_JOGO):
                _pedir_fim(d["pid"], 0)
                fim = time.time() + 60
                while ouvindo(PORTA_JOGO) and time.time() < fim:
                    time.sleep(1)
                time.sleep(5)
            Banco(os.path.join(pasta_mundos(), d["mundo"])).desligar()
            time.sleep(2)
        except (OSError, ValueError, KeyError):
            pass
        if ouvindo(PORTA_JOGO) or ouvindo(PORTA_BANCO):
            raise Erro("Um mundo ficou aberto neste PC e não fechou. Reinicie o computador e tente de novo.")

    def _configurar(self):
        arq = os.path.join(RAIZ, "servidor", "config.lua")
        with open(arq, encoding="utf-8") as f:
            c = f.read()
        for chave, valor in (("serverName", self.nome), ("mysqlPass", self.banco.senha)):
            c = re.sub(rf'(?m)^{chave} = .*$', f'{chave} = "{valor}"', c)
        valores = {chave: self.regras[nome] for nome, (chaves, _, _) in REGRAS.items() for chave in chaves}
        valores.update({chave: str(not self.regras[nome]).lower() for nome, chaves in INFINITOS.items() for chave in chaves})
        for chave, valor in valores.items():
            c = re.sub(rf"(?m)^{chave} = .*$", f"{chave} = {valor}", c)
        with open(arq, "w", encoding="utf-8", newline="\n") as f:
            f.write(c)
        self._quebra(not self.regras["municao"], self.regras["ataque"])
        with open(os.path.join(RAIZ, "servidor", "data", "scripts", "creaturescripts", "player", "kaleria_inicio.lua"),
                  "w", encoding="utf-8", newline="\n") as f:
            f.write(INICIO % (self.regras["ouro"], str(self.regras["soul"]).lower()))
        with open(os.path.join(RAIZ, "servidor", "data", "scripts", "talkactions", "god", "add_skill.lua"),
                  "w", encoding="utf-8", newline="\n") as f:
            f.write(ADDSKILL)

    def _quebra(self, gasta, ataque):
        """As opcoes do servidor so poupam a spear comum, flechas e bolts. Royal spear, estrelas e outras armas
        de arremesso quebram por sorteio definido no item: zera a chance, guardando a original ao lado.
        Com o ataque mais rapido a chance cai na mesma medida, senao as spears acabariam varias vezes mais cedo."""
        def nova(m):
            return str(max(1, round(int(m[2]) / ataque)) if gasta else 0)
        for arq, com, sem in (
                (("items", "items.xml"), r'(key="breakChance" value=")(\d+)(")/>', lambda m: f'{m[1]}{nova(m)}" normal="{m[2]}"/>'),
                (("scripts", "weapons", "scripts", "viper_star.lua"), r"(breakChance\()(\d+)(\))$", lambda m: f"{m[1]}{nova(m)}) -- normal {m[2]}")):
            arq = os.path.join(RAIZ, "servidor", "data", *arq)
            with open(arq, "rb") as f:
                antes = f.read().decode("latin-1")
            c = re.sub(r'value="\d+" normal="(\d+)"', r'value="\1"', antes)
            c = re.sub(r"breakChance\(\d+\) -- normal (\d+)", r"breakChance(\1)", c)
            if not gasta or ataque > 1:
                c = re.sub("(?m)" + com, sem, c)
            if c != antes:
                with open(arq + ".tmp", "wb") as f:
                    f.write(c.encode("latin-1"))
                os.replace(arq + ".tmp", arq)

    def _anotar(self):
        _gravar_ficha(self.nome, {"id": self.id, "senha": self.senha, "maximo": self.maximo, "fechado": self.fechado, "regras": self.regras})

    def parar(self):
        self.publico, self.fechado = False, True
        self._anotar()

    def chamar_amigos(self, senha, maximo=""):
        """O mundo abre so para o dono. A partir daqui ele aparece para os amigos e aceita a entrada deles."""
        senha = senha.strip()
        if not re.fullmatch(r"[ -~]{0,28}", senha):
            raise Erro("Use uma senha sem acentos, com até 28 letras.")
        # Vazio = sem limite. O numero conta com o dono
        if maximo and not (re.fullmatch(r"[0-9]{1,3}", maximo) and int(maximo) >= 2):
            raise Erro("O máximo de jogadores vai de 2 a 999, contando com você.\n\nDeixe vazio para não ter limite.")
        self.senha, self.maximo, self.fechado = senha, int(maximo or 0), False
        self._anotar()
        self.publico = True

    def preparar_gm(self):
        """GM do dono, em uma conta separada: os personagens normais dele continuam sem poderes.
        So o programa do dono chama isto; nada que chega pela rede cria administrador.
        A senha e propria e nunca vai para o mundo dos outros."""
        senha = self.senha_gm
        with self.trava:
            conta = _conferir_conta(self.banco, self.gm, senha)
            if conta is False:
                raise Erro("O GM deste mundo foi criado em outro PC.")
            if conta is None:
                self.banco.sql(f"INSERT INTO accounts (name, email, password, type) VALUES ('g{secrets.token_hex(8)}', "
                               f"{texto(self.gm)}, '{hashlib.sha1(senha.encode()).hexdigest()}', 5);")
                conta = _conferir_conta(self.banco, self.gm, senha)
            if not fichas(self.banco, conta):
                self.banco.sql("INSERT INTO players (name, group_id, account_id, level, vocation, health, healthmax, experience, lookbody, "
                               "lookfeet, lookhead, looklegs, looktype, maglevel, mana, manamax, manaspent, town_id, conditions, cap, sex, lastlogin) "
                               f"VALUES ({texto(NOME_GM)}, 6, {conta}, 100, 0, 1000, 1000, 15694800, 113, 115, 95, 39, 75, 0, "
                               "1000, 1000, 0, 8, '', 5000, 1, 1);")  # lastlogin 1: pula a tela de roupa e os itens de iniciante
            return self.gm, senha, NOME_GM

    def so_dono(self, email):
        if not self.publico and email not in (self.dono, self.gm):
            raise Erro("Esse mundo ainda não foi aberto para amigos.\n\nPeça para o dono clicar em Chamar amigos.")

    def presentes(self):
        """Nomes de quem esta jogando. O servidor so conta no banco a cada 10 minutos, entao usa o registro dele."""
        quando, dentro = self._contagem
        if time.time() - quando > 1:
            dentro = set()
            with open(os.path.join(self.pasta, "servidor.log"), encoding="utf-8", errors="replace") as f:
                for nome, fez in re.findall(r"\[info\] (.{1,40}?) has logged (in\. \(Protocol|out)", f.read()):
                    (dentro.discard if fez == "out" else dentro.add)(nome)
            self._contagem = (time.time(), dentro)
        return dentro

    def conferir_vaga(self, email):
        """A vaga do dono fica sempre guardada, e quem ja esta dentro pode reconectar."""
        if not self.maximo or email in (self.dono, self.gm):
            return
        linhas = self.banco.sql("SELECT p.name, a.email FROM players p JOIN accounts a ON a.id = p.account_id;")
        de_quem = {l[0]: l[1] for l in linhas}
        amigos = {de_quem.get(nome, nome) for nome in self.presentes()} - {self.dono, self.gm}
        if email not in amigos and len(amigos) >= self.maximo - 1:
            raise Erro(f"Esse mundo está cheio. O limite é de {self.maximo} jogadores.")

    def cartaz(self):
        """O que qualquer um na rede pode ver deste mundo."""
        return {"id": self.id, "nome": self.nome, "jogadores": len(self.presentes()), "maximo": self.maximo,
                "trancado": bool(self.senha)}

    def _anunciar(self):
        """Responde a quem procura mundos na rede. Se a porta estiver ocupada, o mundo so nao aparece na lista."""
        try:
            k = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            k.bind(("0.0.0.0", PORTA_BUSCA))
        except OSError:
            return
        self.busca = k

        def ouvir():
            # Com o mundo aberto o PC nao dorme sozinho (so a tela apaga): os amigos e o celular cairiam. Vale ate esta thread acabar
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
            while self.busca is k:
                try:
                    dados, quem = k.recvfrom(64)
                    if dados == PERGUNTA and self.publico:
                        k.sendto(json.dumps(self.cartaz()).encode(), quem)
                except ConnectionResetError:
                    continue
                except OSError:
                    return
        threading.Thread(target=ouvir, daemon=True).start()

    def _salvando(self):
        with open(os.path.join(self.pasta, "servidor.log"), encoding="utf-8", errors="replace") as f:
            return "shutting game server down" in f.read()[-4000:]

    def fechar(self):
        if self.busca:
            k, self.busca = self.busca, None
            k.close()
        if self.http:
            self.http.shutdown()
            self.http.server_close()
            self.http = None
        if self.canary and self.canary.poll() is None:
            self.avisar("Salvando o mundo...")
            _pedir_fim(self.canary.pid, 0)
            try:
                try:
                    self.canary.wait(15)
                except subprocess.TimeoutExpired:
                    # Ainda vivo: ou esta salvando, ou nao ouviu. O sinal 1 nunca e ignorado, mas pode fechar sem salvar
                    self.canary.wait(45) if self._salvando() else _pedir_fim(self.canary.pid, 1)
                    self.canary.wait(120)
            except subprocess.TimeoutExpired:
                self.avisar("O servidor não respondeu e foi encerrado.")
                self.canary.kill()
                self.canary.wait(20)
        self.canary = None
        if self.banco and self.banco.proc and self.banco.proc.poll() is None:
            if self.ao_salvar and self.banco.senha:
                try:
                    self.ao_salvar(self.banco, self.id)
                except Exception as e:  # guardar copias nunca pode impedir o mundo de fechar
                    self.avisar(f"Aviso: {e}"[:200])
            self.banco.desligar()
        self.banco = None


# ---------------------------------------------------------------- atualizacao

def _numeros(versao):
    m = re.fullmatch(r"v?(\d{1,4})\.(\d{1,4})(?:\.(\d{1,4}))?", str(versao).strip())
    return tuple(int(x or 0) for x in m.groups()) if m else (0, 0, 0)


def procurar_atualizacao():
    """Devolve a versao publicada no GitHub, se for mais nova que esta. Sem internet, devolve None."""
    try:
        req = urllib.request.Request(NOVIDADES, headers={"User-Agent": "KaleriaHostServer", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=15) as f:
            d = json.loads(f.read(2_000_000))
        if _numeros(d["tag_name"]) <= _numeros(VERSAO):
            return None
        bons = [a for a in d["assets"] if re.fullmatch(r"Kaleria.*\.exe", a["name"]) and a["browser_download_url"].startswith(BAIXAR_DE)
                and re.fullmatch(r"sha256:[0-9a-f]{64}", a.get("digest") or "")]
        bons.sort(key=lambda a: "Atualizacao" not in a["name"])  # o pacote leve vem antes do instalador completo
        if bons:
            return {"versao": ".".join(map(str, _numeros(d["tag_name"]))), "url": bons[0]["browser_download_url"],
                    "sha256": bons[0]["digest"][7:], "tamanho": int(bons[0]["size"])}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass


def baixar_atualizacao(nova, progresso, desistiu=lambda: False):
    """Baixa o instalador e so aceita se for igual ao que o GitHub publicou. Devolve o caminho dele."""
    pasta = os.path.join(RAIZ, "atualizacao")
    shutil.rmtree(pasta, ignore_errors=True)
    destino = os.path.join(pasta, "atualizar.exe")
    soma, lido = hashlib.sha256(), 0
    try:
        os.makedirs(pasta, exist_ok=True)
        req = urllib.request.Request(nova["url"], headers={"User-Agent": "KaleriaHostServer"})
        with urllib.request.urlopen(req, timeout=30) as f, open(destino + ".tmp", "wb") as s:
            while bloco := f.read(1 << 18):
                lido += len(bloco)
                if desistiu() or lido > nova["tamanho"]:
                    break
                soma.update(bloco)
                s.write(bloco)
                progresso(lido * 100 // nova["tamanho"])
        if lido == nova["tamanho"] and soma.hexdigest() == nova["sha256"] and not desistiu():
            os.replace(destino + ".tmp", destino)
            return destino
    except OSError:
        pass
    shutil.rmtree(pasta, ignore_errors=True)
    raise Erro("Não consegui baixar a atualização.\n\nVeja sua internet e tente de novo.")


def instalar_atualizacao(arquivo):
    """O instalador espera este programa fechar, troca os arquivos e abre o jogo de novo."""
    subprocess.Popen([arquivo, "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/ABRIR=1"], cwd=os.path.dirname(arquivo),
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ---------------------------------------------------------------- mapa e graficos
# O setup do site nao leva estes arquivos: na primeira vez, o programa busca nos projetos que os publicam.

MAPA = ("https://github.com/opentibiabr/canary/releases/download/v3.2.0/otservbr.otbm", 183164521,
        "cdf78914b51f568c2011f29aa0755be0229fdc97c75ce01822f6b4011608ee30")
# O zip tem o cliente inteiro, mas a pasta assets vem primeiro: a conexao para quando ela acaba
GRAFICOS = ("https://codeload.github.com/dudantas/tibia-client/zip/refs/tags/13.40.93b0a1", 107300000,
            "e3a85534277e303c8c9b3fe881912424b12f4a949d7bb2c03cdec1fc68e085c6",
            "01a391698162480e355f277bc0db100fbef5748c46be3c0db51fe4d8fc964b6c")


def _onde_mapa(raiz):
    return os.path.join(raiz, "servidor", "data-otservbr-global", "world", "otservbr.otbm")


def _onde_graficos(raiz):
    return os.path.join(raiz, "cliente", "data", "things", "1340")


def faltam_arquivos():
    try:
        return os.path.getsize(_onde_mapa(RAIZ)) != MAPA[1] or not os.path.exists(os.path.join(_onde_graficos(RAIZ), "catalog-content.json"))
    except OSError:
        return True


class _Parou(Exception):
    """A pessoa fechou o jogo no meio."""


def _baixar_mapa(destino, conta):
    """Continua de onde parou, se a internet caiu."""
    url, tamanho, certo = MAPA
    parte, soma, lido = destino + ".parte", hashlib.sha256(), 0
    if os.path.exists(parte):
        with open(parte, "rb") as f:
            while bloco := f.read(1 << 20):
                soma.update(bloco)
                lido += len(bloco)
        conta(lido)
    if lido < tamanho:
        req = urllib.request.Request(url, headers={"User-Agent": "KaleriaHostServer", **({"Range": f"bytes={lido}-"} if lido else {})})
        with urllib.request.urlopen(req, timeout=30) as f:
            if lido and f.status != 206:
                conta(-lido)
                soma, lido = hashlib.sha256(), 0
            with open(parte, "ab" if lido else "wb") as s:
                while bloco := f.read(1 << 18):
                    s.write(bloco)
                    soma.update(bloco)
                    lido += len(bloco)
                    conta(len(bloco))
    if lido >= tamanho and soma.hexdigest() != certo:
        os.remove(parte)
        raise OSError("mapa diferente do esperado")
    if lido < tamanho:
        raise OSError("conexao interrompida")
    os.replace(parte, destino)


def _baixar_graficos(destino, conta):
    """Le o zip enquanto ele chega, sem guardar, e fica so com a pasta assets."""
    url, _, certo, _ = GRAFICOS
    novo, somas, buf = destino + ".novo", {}, b""
    shutil.rmtree(novo, ignore_errors=True)
    os.makedirs(novo)
    req = urllib.request.Request(url, headers={"User-Agent": "KaleriaHostServer"})
    with urllib.request.urlopen(req, timeout=60) as f:
        def mais():
            nonlocal buf
            b = f.read1(1 << 18)
            if not b:
                raise OSError("conexao interrompida")
            conta(len(b))
            buf += b

        def tirar(n):
            nonlocal buf
            while len(buf) < n:
                mais()
            r, buf = buf[:n], buf[n:]
            return r
        while True:
            cab = tirar(30)
            if cab[:4] != b"PK\x03\x04":
                break
            modo, jeito = struct.unpack("<HH", cab[6:10])
            comprimido, (nome, extra) = struct.unpack("<I", cab[18:22])[0], struct.unpack("<HH", cab[26:30])
            nome = tirar(nome).decode().partition("/")[2]
            tirar(extra)
            if somas and not nome.startswith("assets/"):
                break
            if jeito == 8:
                z, dados = zlib.decompressobj(-15), []
                while not z.eof:
                    if not buf:
                        mais()
                    dados.append(z.decompress(buf))
                    buf = z.unused_data
                dados = b"".join(dados)
            else:
                dados = tirar(comprimido)
            if modo & 8:  # tamanho anotado depois dos dados
                while len(buf) < 4:
                    mais()
                tirar(16 if buf[:4] == b"PK\x07\x08" else 12)
            if m := re.fullmatch(r"assets/([\w.-]+)", nome):
                somas[m[1]] = hashlib.sha256(dados).hexdigest()
                with open(os.path.join(novo, m[1]), "wb") as s:
                    s.write(dados)
    if hashlib.sha256("".join(f"{n} {somas[n]}\n" for n in sorted(somas)).encode()).hexdigest() != certo:
        raise OSError("graficos diferentes do esperado")
    with open(os.path.join(novo, "assets.json.sha256"), "w") as s:  # o cliente usa para dizer qual versao tem
        s.write(GRAFICOS[3])
    shutil.rmtree(destino, ignore_errors=True)
    os.rename(novo, destino)


def _anotar_falha(texto):
    """Guarda o motivo tecnico em baixar.log, na pasta do jogo: a mensagem na tela e sempre a mesma."""
    try:
        with open(os.path.join(RAIZ, "baixar.log"), "a", encoding="utf-8") as s:
            s.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {VERSAO} {texto}\n")
    except OSError:
        pass


def baixar_arquivos(avisar, desistiu=lambda: False):
    raiz, trava = raiz_curta(), threading.Lock()
    mapa, graficos = _onde_mapa(raiz), _onde_graficos(raiz)
    fazer = [(_baixar_mapa, mapa, MAPA[1])] if not (os.path.exists(mapa) and os.path.getsize(mapa) == MAPA[1]) else []
    if not os.path.exists(os.path.join(graficos, "catalog-content.json")):
        fazer.append((_baixar_graficos, graficos, GRAFICOS[1]))
    feito, falhas = [0] * len(fazer), []

    def um(i, f, destino):
        def conta(n):
            if desistiu():
                raise _Parou
            with trava:
                feito[i] += n
                p = sum(feito) * 100 // sum(t for _, _, t in fazer)
                avisar(f"Baixando o mapa e os gráficos: {max(0, min(99, p))}%.\nSó na primeira vez.")
        # A verificacao do certificado do GitHub as vezes falha por alguns minutos e depois volta sozinha
        # (CERTIFICATE_VERIFY_FAILED): cerca de 2 minutos de novas tentativas antes de desistir
        esperas = (2, 5, 10, 20, 30, 45)
        for vez in range(len(esperas) + 1):
            feito[i] = 0
            try:
                return f(destino, conta)
            except _Parou:
                return falhas.append("")
            except (OSError, http.client.HTTPException, zlib.error, struct.error, ValueError) as e:
                erro = e
                _anotar_falha(f"{f.__name__}, tentativa {vez + 1}: {type(e).__name__}: {e}")
                if vez < len(esperas):
                    fim = time.time() + esperas[vez]
                    while time.time() < fim:
                        if desistiu():
                            return falhas.append("")
                        time.sleep(0.5)
        falhas.append(str(erro))
    ts = [threading.Thread(target=um, args=(i, f, d)) for i, (f, d, _) in enumerate(fazer)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    if any(falhas):
        raise Erro("Não consegui baixar o mapa e os gráficos.\n\nVeja sua internet e o espaço no disco e tente de novo.")


def abrir_jogo(porta, token):
    # 0x16 = portugues, do Brasil ou de Portugal
    idioma = "pt" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x16 else "en"
    pasta = os.path.join(raiz_curta(), "cliente")
    return subprocess.Popen([os.path.join(pasta, "otclient_gl_x64.exe")], cwd=pasta,
                            env={**os.environ, "TL_AGENTE": f"{porta}:{token}", "TL_IDIOMA": idioma}, creationflags=SEM_JANELA,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__" and sys.argv[1:2] == ["--fim"]:
    k = ctypes.windll.kernel32
    k.FreeConsole()
    if k.AttachConsole(int(sys.argv[2])):
        k.SetConsoleCtrlHandler(None, True)
        k.GenerateConsoleCtrlEvent(int(sys.argv[3]), 0)
        time.sleep(1)
