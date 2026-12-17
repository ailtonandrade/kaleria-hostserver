"""Abre o jogo e atende a tela inicial dele: abrir mundo, entrar com codigo e escolher personagem.
Roda escondido e termina junto com o jogo, salvando o mundo se ele estiver aberto."""
import ctypes
import hmac
import json
import os
import secrets
import shutil
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import controle
import nucleo as n
from navegador import celular

JOGADOR = os.path.join(n.RAIZ, "jogador.json")      # identidade deste PC, criada sozinha
COPIAS = os.path.join(n.RAIZ, "personagens")        # copias dos meus personagens, para levar a outros mundos
VISITADOS = os.path.join(n.RAIZ, "visitados.json")    # mundos onde ja joguei, com a foto da ultima posicao
ACOES = ("mundo", "codigo", "visitar", "procurar", "foto", "personagem", "novo", "fechar",
         "chamar", "parar", "ver_rede", "liberar", "atualizar", "regras", "controle")


class Agente:
    def __init__(self):
        self.mundo, self.ocupado, self.status = None, False, ""
        self.erro, self.erro_id = "", 0
        self.sala, self.sala_id, self.destino = None, 0, None
        self.achados, self.procurando, self.pede, self.pede_id = {}, False, None, 0
        self.ir, self.ir_id = None, 0
        self.rede = True
        self.nova, self.instalador, self.fechou = None, "", False
        self.abriu_id, self.celular = 0, celular.Celular(n.raiz_curta(), os.path.join(n.RAIZ, "celular"), n.VERSAO)
        self.pad = controle.Controle(os.path.join(n.RAIZ, "controle.json"))
        self.trava, self.token = threading.Lock(), secrets.token_hex(16)
        os.makedirs(COPIAS, exist_ok=True)
        try:
            with open(VISITADOS, encoding="utf-8") as f:
                self.visitados = json.load(f)
        except (OSError, ValueError):
            self.visitados = {}
        try:
            with open(JOGADOR, encoding="utf-8") as f:
                j = json.load(f)
            # senha: a de antes da 0.3.1, igual em todos os mundos. So serve para reconhecer e trocar contas antigas
            self.login, self.senha, self.mundos = j["login"], j["senha"], j.get("mundos", {})
        except (OSError, ValueError, KeyError):
            self.login, self.senha, self.mundos = f"j{secrets.token_hex(6)}@local", secrets.token_hex(12), {}
            self._gravar_jogador()

    def _gravar_jogador(self):
        with open(JOGADOR + ".tmp", "w", encoding="utf-8") as f:
            json.dump({"login": self.login, "senha": self.senha, "mundos": self.mundos}, f)
        os.replace(JOGADOR + ".tmp", JOGADOR)

    def _guardar_senha(self, id_, senha):
        """Guarda antes de usar. As velhas ficam: um mundo falso com o mesmo id nao apaga a senha do verdadeiro."""
        m = self.mundos.setdefault(id_, {})
        if senha not in m.setdefault("senhas", []):
            m["senhas"].insert(0, senha)
            self._gravar_jogador()

    def _senhas_do_dono(self, id_):
        m = self.mundos.setdefault(id_, {})
        if not m.get("dono"):
            m["dono"], m["gm"] = secrets.token_hex(12), secrets.token_hex(12)
            self._gravar_jogador()
        return m["dono"], m["gm"]

    def _senhas(self, id_):
        m = self.mundos.get(id_, {})
        # A de dono so e testada no mundo aberto aqui. A do GM nunca entra nesta lista
        return ([m["dono"]] if self.mundo and self.mundo.id == id_ and m.get("dono") else []) + m.get("senhas", [])

    def avisar(self, t):
        self.status = t

    def meu_codigo(self):
        return n.fazer_codigo(n.ips_locais()[0], self.mundo.segredo) if self.mundo else ""

    def lembrar(self, id_, **k):
        self.visitados.setdefault(id_, {}).update(k)
        with open(VISITADOS + ".tmp", "w", encoding="utf-8") as f:
            json.dump(self.visitados, f)
        os.replace(VISITADOS + ".tmp", VISITADOS)

    def _linha(self, id_, nome, **k):
        v = self.visitados.get(id_, {})
        return {"id": id_, "nome": nome, "personagem": v.get("personagem", ""), "level": v.get("level", 0),
                "foto": v.get("foto", ""), "quando": v.get("quando", 0), **k}

    def estado(self):
        meus, ids = [], set()
        for m in n.listar_mundos():
            f = n.ficha_mundo(m)
            id_ = f["id"] if f else ""
            ids.add(id_)
            meus.append(self._linha(id_, m, estado="meu", jogadores=-1, maximo=0,
                                    regras=f["regras"] if f else n.ler_regras(None)))
        achados = dict(self.achados)
        outros = [self._linha(i, a["nome"], jogadores=a["jogadores"], maximo=a["maximo"],
                              estado="cheio" if 0 < a["maximo"] <= a["jogadores"] else
                              "senha" if a["trancado"] and i not in self.visitados else "aberto") for i, a in achados.items() if i not in ids]
        outros += [self._linha(i, v.get("nome", "?"), estado="fechado", jogadores=-1, maximo=0)
                   for i, v in dict(self.visitados).items() if i not in ids and i not in achados]
        meus.sort(key=lambda x: -x["quando"])
        outros.sort(key=lambda x: (x["estado"] == "fechado", -x["quando"], x["nome"]))
        return {"ocupado": self.ocupado, "status": self.status, "erro": self.erro, "erroId": self.erro_id,
                "mundos": meus, "outros": outros, "aberto": self.mundo.nome if self.mundo else "", "codigo": self.meu_codigo(),
                "semRede": n.ips_locais()[0] == "127.0.0.1",
                "sala": self.sala, "salaId": self.sala_id, "ir": self.ir, "irId": self.ir_id,
                "publico": bool(self.mundo and self.mundo.publico), "senhaMundo": self.mundo.senha if self.mundo else "", "rede": self.rede,
                "maximo": self.mundo.maximo if self.mundo else 0, "abriuId": self.abriu_id,
                "celular": {"qr": self.celular.qr, "link": self.celular.link, "preparando": self.celular.preparando, "feito": self.celular.feito},
                "pede": self.pede, "pedeId": self.pede_id,
                "versaoNova": self.nova["versao"] if self.nova else "", "sair": bool(self.instalador),
                "controle": {"tipo": self.pad.tipo, "botoes": sorted(self.pad.botoes), "mapa": self.pad.mapa}}

    def tarefa(self, inicio, f, precisa=True):
        """precisa: antes, busca o mapa e os graficos que faltarem. Se falhar, o proximo clique tenta de novo."""
        with self.trava:
            if self.ocupado:
                return
            self.ocupado, self.status = True, inicio

        def rodar():
            try:
                if precisa and n.faltam_arquivos():
                    n.baixar_arquivos(self.avisar, lambda: self.fechou)
                    if self.fechou:
                        return
                    self.avisar(inicio)
                f()
            except n.PrecisaSenha as e:
                self.pede = {"id": self.tentando, "aviso": str(e)}
                self.pede_id += 1
            except n.Erro as e:
                self.erro = str(e)
                self.erro_id += 1
            except Exception as e:
                self.erro = f"Erro inesperado: {e}"[:300]
                self.erro_id += 1
            finally:
                self.ocupado, self.status = False, ""
        threading.Thread(target=rodar).start()

    # ------------------------------------------------------ copias dos meus personagens
    def _guardar_copias(self, banco, id_):
        conta = n._conferir_conta(banco, self.login, self._senhas_do_dono(id_)[0])
        for p in n.fichas(banco, conta) if conta else []:
            d = {**p, "mundo": self.mundo_nome, "dados": n.exportar(banco, p["nome"])}
            arq = os.path.join(COPIAS, f"{self.mundo_nome} - {p['nome']}.json")
            with open(arq + ".tmp", "w", encoding="utf-8") as f:
                json.dump(d, f)
            os.replace(arq + ".tmp", arq)

    def _copias(self):
        r = {}
        for a in sorted(os.listdir(COPIAS)):
            if a.endswith(".json"):
                try:
                    with open(os.path.join(COPIAS, a), encoding="utf-8") as f:
                        d = json.load(f)
                    r[a] = {"nome": d["nome"], "level": d["level"], "voc": d["voc"], "mundo": d["mundo"], "dados": d["dados"]}
                except (OSError, ValueError, KeyError):
                    continue
        return r

    # ------------------------------------------------------ pedidos da tela
    def _abrir_sala(self, ip, **acesso):
        id_, senha, nova, existe = n.escolher_senha(ip, self.login, self._senhas, self.senha)
        if nova:
            self._guardar_senha(id_, nova)
        if not existe and self.mundo and self.mundo.id == id_:
            senha = self.mundo.senha_dono  # antes de entrar: o mundo recusa o nome do dono com outra senha
        r = n.entrar(ip, self.login, senha, olhar=True, nova=nova, **acesso)
        self.entrada = (id_, nova or senha)
        aqui = [{**p, "copia": "", "de": ""} for p in r["personagens"]]
        nomes = {p["nome"] for p in aqui}
        meu = self.mundo and self.mundo.id == r["id"]
        levar = [{"nome": c["nome"], "level": c["level"], "voc": c["voc"], "copia": a, "de": c["mundo"]}
                 for a, c in self._copias().items() if c["nome"] not in nomes and not (meu and c["mundo"] == self.mundo.nome)]
        # O dono tambem pode entrar como GM
        gm = [{"nome": n.NOME_GM, "level": 0, "voc": 0, "copia": "", "de": "", "gm": True}] if meu and (aqui or levar) else []
        self.sala, self.destino = {"mundo": r["mundo"], "personagens": aqui + levar + gm}, (ip, acesso)
        self.sala_id += 1

    def _sala_do_codigo(self, codigo):
        ip, segredo = n.ler_codigo(codigo)
        self._abrir_sala(ip, segredo=segredo.hex())

    def procurar(self, d=None):
        if self.procurando:
            return
        self.procurando = True

        def rodar():
            try:
                self.achados = n.procurar([v["ip"] for v in self.visitados.values() if v.get("ip")][-20:])
            finally:
                self.procurando = False
        threading.Thread(target=rodar, daemon=True).start()

    def visitar(self, d):
        id_ = self.tentando = str(d.get("id", ""))

        def f():
            a = self.achados.get(id_)
            if not a:
                raise n.Erro("Esse mundo está fechado agora.")
            self._abrir_sala(a["ip"], chave=str(d.get("chave", "")))
        self.tarefa("Entrando no mundo...", f)

    def foto(self, d):
        """O jogo tira a foto e guarda; aqui so anotamos qual e a mais nova de cada mundo."""
        if d.get("id") in self.visitados:
            self.lembrar(d["id"], foto=str(d.get("arquivo", "")), level=int(d.get("level", 0)), quando=int(time.time()))

    def mundo_(self, d):
        nome = " ".join(str(d.get("mundo", "")).split())

        def f():
            if self.mundo and self.mundo.nome != nome:
                raise n.Erro("Feche primeiro o mundo que está aberto.")
            if not self.mundo:
                if d.get("criar") and nome.lower() in (m.lower() for m in n.listar_mundos()):
                    raise n.Erro("Você já tem um mundo com esse nome.")
                m = n.Mundo(nome, self.avisar, self._guardar_copias, self.login, d.get("regras"), self._senhas_do_dono)
                self.mundo_nome = nome
                # Os arquivos do celular vao sendo feitos enquanto o mapa carrega
                threading.Thread(target=self.celular.adiantar, daemon=True).start()
                m.hospedar()
                self.mundo = m
                # Ja abre para o celular, o navegador e os amigos, a nao ser que o dono tenha clicado em Parar
                if not m.fechado and not d.get("so_abrir"):
                    self._chamar(m.senha, str(m.maximo or ""), sozinho=True)
            # Abrir sem jogar: o mundo fica no ar para os amigos e o celular, com a senha e o maximo de antes
            if d.get("so_abrir"):
                self._chamar(self.mundo.senha, str(self.mundo.maximo or ""))
                self.abriu_id += 1
                return
            # O dono entra direto no proprio PC: joga sem rede, e nao cai se o Wi-Fi cair
            self._abrir_sala("127.0.0.1", segredo=self.mundo.segredo.hex())
        self.tarefa("Abrindo o mundo...", f)

    def regras(self, d):
        def f():
            if self.mundo:
                raise n.Erro("Salve e feche o mundo primeiro.")
            nome = str(d.get("mundo", ""))
            if nome not in n.listar_mundos():
                raise n.Erro("Não achei esse mundo.")
            n.mudar_regras(nome, d.get("regras"))
        self.tarefa("Salvando as regras...", f)

    def codigo(self, d):
        self.tarefa("Procurando o mundo...", lambda: self._sala_do_codigo(str(d.get("codigo", ""))))

    def _entrar(self, copia=None, novo=None, nome=None):
        ip, acesso = self.destino
        id_, senha = self.entrada
        if not (self.mundo and self.mundo.id == id_):
            self._guardar_senha(id_, senha)
        r = n.entrar(ip, self.login, senha, personagem=copia, novo=novo, **acesso)
        nome = r["nome"] or nome
        level = next((p["level"] for p in r["personagens"] if p["nome"] == nome), 0)
        self.lembrar(r["id"], nome=r["mundo"], ip=ip, personagem=nome, level=level, quando=int(time.time()))
        self.ir = {"ip": ip, "login": self.login, "senha": senha, "nome": nome, "id": r["id"]}
        self.ir_id += 1

    def personagem(self, d):
        def f():
            if d.get("gm"):
                if not self.mundo:
                    raise n.Erro("Só o dono entra como GM, com o mundo aberto.")
                login, senha, nome = self.mundo.preparar_gm()
                # Sem id: a foto e o personagem da lista de mundos continuam sendo os de verdade
                self.ir = {"ip": self.destino[0], "login": login, "senha": senha, "nome": nome, "id": ""}
                self.ir_id += 1
                return
            c = self._copias().get(str(d.get("copia", ""))) if d.get("copia") else None
            if d.get("copia") and not c:
                raise n.Erro("Não achei a cópia desse personagem.")
            self._entrar(copia=c and c["dados"], nome=str(d.get("nome", "")))
        self.tarefa("Entrando...", f)

    def novo(self, d):
        self.tarefa("Criando personagem...", lambda: self._entrar(
            novo={"nome": d.get("nome", ""), "vocacao": d.get("voc", 0), "sexo": d.get("sexo", 1)}))

    def _chamar(self, senha, maximo, sozinho=False):
        m = self.mundo
        m.chamar_amigos(senha, maximo)
        ip = n.ips_locais()[0]
        if self.celular.servidor and f"//{ip}:" not in self.celular.link:  # o PC trocou de rede
            self.celular.desligar()
        if ip == "127.0.0.1":  # sem rede: nao ha como o celular chegar aqui
            return

        def f():
            try:
                self.celular.ligar(ip, m.segredo.hex(), m.cartaz, n.PORTA_LOGIN, n.PORTA_JOGO)
            except Exception as e:  # sem celular, o mundo continua aberto para os PCs
                if sozinho:  # ninguem pediu agora: a janela Chamar amigos ja explica
                    return
                self.erro = f"O celular não vai funcionar agora: {e}"[:300]
                self.erro_id += 1
        if not self.celular.servidor:
            self.celular.preparando = True
            threading.Thread(target=f, daemon=True).start()

    def chamar(self, d):
        def f():
            if self.mundo:
                self._chamar(str(d.get("chave", "")), str(d.get("maximo", "")).strip())
        self.tarefa("Abrindo para amigos...", f)

    def parar(self, d):
        if self.mundo:
            self.mundo.parar()

    def ver_rede(self, d=None):
        def f():
            self.rede = n.rede_liberada()
        threading.Thread(target=f, daemon=True).start()

    def liberar(self, d):
        """Quem decide e a pessoa: o Windows pergunta antes de deixar."""
        def f():
            ctypes.windll.shell32.ShellExecuteW(None, "runas", os.path.join(n.RAIZ, "Kaleria HostServer.exe"), "--liberar", None, 1)
            for _ in range(20):
                self.rede = n.rede_liberada()
                if self.rede:
                    break
                time.sleep(1)
        threading.Thread(target=f, daemon=True).start()

    def ver_versao(self):
        def f():
            self.nova = n.procurar_atualizacao()
        threading.Thread(target=f, daemon=True).start()

    def atualizar(self, d=None):
        """Com a atualizacao baixada, o estado manda o jogo fechar e main() chama o instalador."""
        def f():
            if self.mundo:
                raise n.Erro("Salve e feche o mundo primeiro.")
            if self.nova:
                self.instalador = n.baixar_atualizacao(
                    self.nova, lambda p: self.avisar(f"Baixando a atualização: {p}%"), lambda: self.fechou)
        self.tarefa("Baixando a atualização...", f, precisa=False)

    def controle(self, d):
        """A tela de trocar botoes chama isto sem parar enquanto esta aberta."""
        self.pad.tela = time.monotonic() + 1
        if d.get("botao"):
            self.pad.mudar(d["botao"], d.get("acao_botao"))

    def fechar(self, d=None):
        def f():
            if self.mundo:
                self.celular.desligar()
                self.mundo.fechar()
                self.mundo = None
        self.tarefa("Salvando o mundo...", f, precisa=False)

    def servir(self):
        agente = self

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"  # o cliente recusa respostas 1.0
            timeout = 15

            def log_message(self, *a):
                pass

            def do_POST(self):
                self.close_connection = True
                try:
                    t = int(self.headers.get("Content-Length") or 0)
                    if not 0 < t < 10_000:
                        return self.send_error(413)
                    d = json.loads(self.rfile.read(t).decode("latin-1"))
                    # O segredo impede que outro programa ou uma pagina da web mande no servidor
                    if not hmac.compare_digest(str(d.get("token", "")).encode(), agente.token.encode()):
                        return self.send_error(403)
                    if d.get("acao") in ACOES:
                        (agente.mundo_ if d["acao"] == "mundo" else getattr(agente, d["acao"]))(d)
                    b = json.dumps(agente.estado()).encode()
                except (ValueError, AttributeError, KeyError):
                    return self.send_error(400)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(b)
        http = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=http.serve_forever, daemon=True).start()
        return http.server_address[1]


def main():
    # O instalador olha esta marca para nao mexer nos arquivos com o jogo aberto
    main.marca = ctypes.windll.kernel32.CreateMutexW(None, False, "KaleriaAberto")
    shutil.rmtree(os.path.join(n.RAIZ, "atualizacao"), ignore_errors=True)  # sobra da atualizacao anterior
    a = Agente()
    a.ver_versao()
    if n.faltam_arquivos():
        a.tarefa("Preparando o jogo...", lambda: None)
    jogo = n.abrir_jogo(a.servir(), a.token)
    a.pad.ligar(jogo.pid)
    jogo.wait()
    a.fechou = True
    while a.ocupado:
        threading.Event().wait(0.3)
    if a.mundo:
        a.celular.desligar()
        a.mundo.fechar()
    if a.instalador:
        n.instalar_atualizacao(a.instalador)


if __name__ == "__main__":
    main()
