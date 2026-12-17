"""Jogar pelo navegador do celular: prepara os arquivos, o certificado e o endereco do QR code, e liga a ponte."""
import ctypes
import glob
import hashlib
import os
import secrets
import shutil
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import itens
import montar_web
import ponte
import qrcode

AQUI = os.path.dirname(os.path.abspath(__file__))
PORTA = 8450
DIAS = 800  # validade do certificado


def certificado(pasta, ip):
    """O navegador so roda o jogo em HTTPS. Cada PC faz o seu certificado, que nao sai dele; o celular avisa na
    primeira vez porque ninguem de fora assinou. Guardado, para o aviso nao voltar."""
    crt, key = (os.path.join(pasta, f"https-{ip}.{e}") for e in ("crt", "key"))
    if os.path.exists(crt) and os.path.exists(key) and time.time() - os.path.getmtime(crt) < (DIAS - 30) * 86400:
        return crt, key
    import _ssl  # o OpenSSL que ja vem com o Python
    lib = ctypes.CDLL(os.path.join(os.path.dirname(_ssl.__file__), "libcrypto-3.dll"))
    P = ctypes.c_void_p

    def c(nome, *args):
        f = getattr(lib, nome)
        f.restype = P
        r = f(*args)
        if not r:
            raise OSError("certificado: " + nome)
        return P(r)
    chave = c("EVP_PKEY_Q_keygen", None, None, b"RSA", ctypes.c_size_t(2048))
    x = c("X509_new")
    c("X509_set_version", x, 2)
    c("ASN1_INTEGER_set_uint64", c("X509_get_serialNumber", x), ctypes.c_uint64(secrets.randbits(62) | 1))
    c("X509_gmtime_adj", c("X509_getm_notBefore", x), ctypes.c_long(-86400))
    c("X509_gmtime_adj", c("X509_getm_notAfter", x), ctypes.c_long(DIAS * 86400))
    nome = c("X509_get_subject_name", x)
    c("X509_NAME_add_entry_by_txt", nome, b"CN", 0x1001, b"Kaleria HostServer", -1, -1, 0)
    c("X509_set_issuer_name", x, nome)
    c("X509_set_pubkey", x, chave)
    for tipo, valor in ((b"basicConstraints", b"critical,CA:FALSE"), (b"subjectAltName", b"IP:" + ip.encode()), (b"extendedKeyUsage", b"serverAuth")):
        ext = c("X509V3_EXT_conf_nid", None, None, lib.OBJ_txt2nid(tipo), valor)
        c("X509_add_ext", x, ext, -1)
    c("X509_sign", x, chave, c("EVP_sha256"))

    def texto(nome, *args):
        bio = c("BIO_new", c("BIO_s_mem"))
        c(nome, bio, *args)
        p = P()
        lib.BIO_ctrl.restype = ctypes.c_long
        n = lib.BIO_ctrl(bio, 3, ctypes.c_long(0), ctypes.byref(p))
        return ctypes.string_at(p, n)
    for arq, b in ((key, texto("PEM_write_bio_PrivateKey", chave, None, None, 0, None, None)), (crt, texto("PEM_write_bio_X509", x))):
        with open(arq, "wb") as f:
            f.write(b)
    return crt, key


def _marca(versao):
    """Muda quando o programa ou os graficos mudam: ai os arquivos do celular sao feitos de novo."""
    m = [versao]
    for a in sorted(glob.glob(os.path.join(AQUI, "*.*")) + glob.glob(os.path.join(AQUI, "motor", "*"))):
        m.append(f"{os.path.basename(a)} {os.path.getsize(a)} {int(os.path.getmtime(a))}")
    return hashlib.sha256("\n".join(m).encode()).hexdigest()


class Celular:
    def __init__(self, raiz, pasta, versao):
        """raiz: pasta do programa, em caminho curto. pasta: onde ficam os arquivos gerados."""
        self.raiz, self.pasta, self.versao = raiz, pasta, versao
        self.link = ""
        self.servidor, self.qr, self.vez, self.trava = None, "", 0, threading.Lock()
        self.preparando, self.feito = False, 0

    def _avisar(self, p):
        self.feito = p

    def _preparar(self):
        site, marca = os.path.join(self.pasta, "site"), _marca(self.versao)
        try:
            with open(os.path.join(site, "pronto.txt")) as f:
                if f.read() == marca:
                    return site
        except OSError:
            pass
        novo = site + ".novo"
        montar_web.montar(self.raiz, novo, avisar=self._avisar)
        with open(os.path.join(novo, "pronto.txt"), "w") as f:
            f.write(marca)
        shutil.rmtree(site, ignore_errors=True)
        os.rename(novo, site)
        return site

    def adiantar(self):
        try:
            with self.trava:
                os.makedirs(self.pasta, exist_ok=True)
                self._preparar()
        except Exception:  # ligar() tenta de novo e conta o erro
            pass

    def ligar(self, ip, segredo, cartaz, entrada, jogo):
        """Demora alguns segundos na primeira vez. Se o mundo fechar no meio, desiste."""
        self.vez += 1
        vez = self.vez
        self.preparando, self.feito = True, 0
        try:
            with self.trava:
                os.makedirs(self.pasta, exist_ok=True)
                site = self._preparar()
                figuras = itens.Itens(os.path.join(self.raiz, "cliente", "data", "things", "1340"))
                cert = certificado(self.pasta, ip)
                if vez != self.vez or self.servidor:
                    return
                # O segredo vai depois do #, que o navegador nao manda a ninguem: quem le o QR entra sem a senha do mundo
                self._desenhar(f"https://{ip}:{PORTA}/#{segredo}")
                self.servidor = ponte.ligar(PORTA, site, figuras, cartaz, "0.0.0.0", cert, entrada, jogo)
        finally:
            if vez == self.vez:
                self.preparando = False

    def _desenhar(self, endereco):
        """O cliente mostra a imagem pelo nome, e guarda na memoria as que ja viu: cada endereco tem o seu."""
        pasta = os.path.join(self.raiz, "cliente", "data", "celular")
        shutil.rmtree(pasta, ignore_errors=True)
        os.makedirs(pasta, exist_ok=True)
        nome = "qr_" + hashlib.sha256(endereco.encode()).hexdigest()[:16]
        with open(os.path.join(pasta, nome + ".png"), "wb") as f:
            f.write(qrcode.png(qrcode.qr(endereco)))
        self.link, self.qr = endereco, nome

    def desligar(self):
        self.vez += 1
        self.preparando, self.qr, self.link = False, "", ""
        s, self.servidor = self.servidor, None
        if s:
            s.shutdown()
            s.server_close()
        shutil.rmtree(os.path.join(self.raiz, "cliente", "data", "celular"), ignore_errors=True)
