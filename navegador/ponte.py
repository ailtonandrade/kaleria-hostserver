"""Ponte do celular: entrega a pagina, repassa login e traduz WebSocket <-> servidor do jogo. Uma porta so."""
import base64, hashlib, http.client, json, os, re, select, socket, ssl, struct, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
TIPOS = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".wasm": "application/wasm", ".data": "application/octet-stream", ".jpg": "image/jpeg", ".png": "image/png"}

class H(BaseHTTPRequestHandler):
    protocol_version, timeout = "HTTP/1.1", 120
    def log_message(self, *a): pass
    def responder(self, tipo, tam, cache="no-cache"):
        self.send_response(200)
        for k, v in (("Content-Type", tipo), ("Content-Length", str(tam)), ("Cache-Control", cache), ("Cross-Origin-Opener-Policy", "same-origin"),
                     ("Cross-Origin-Embedder-Policy", "require-corp"), ("Cross-Origin-Resource-Policy", "same-origin")):
            self.send_header(k, v)
        self.end_headers()

    def do_GET(self):
        if self.path == "/jogo": return self.jogo()
        if self.path == "/mundo":
            b = json.dumps(self.server.cartaz()).encode()
            self.responder("application/json", len(b))
            return self.wfile.write(b)
        if m := re.fullmatch(r"/item/(\d{1,6})-(\d{1,5})\.png", self.path):
            b = self.server.itens.png(int(m[1]), int(m[2]))
            if not b: return self.send_error(404)
            self.responder("image/png", len(b), "public, max-age=604800")
            return self.wfile.write(b)
        if m := re.fullmatch(r"/mapa/(\d{1,4})-(\d{1,4})-(\d{1,2})\.png", self.path):
            b = self.server.itens.mapa(*map(int, m.groups()))
            if not b: return self.send_error(404)
            self.responder("image/png", len(b), "public, max-age=604800")
            return self.wfile.write(b)
        nome = "index.html" if self.path.split("?")[0] == "/" else self.path.split("?")[0][1:]
        if nome not in ("index.html", "hud.css", "hud.js", "fundo.png", "logo.png", "icone.png", "otclient.js", "otclient.wasm", "otclient.data"): return self.send_error(404)
        arq = os.path.join(self.server.site, nome)
        with open(arq, "rb") as f:
            self.responder(TIPOS[os.path.splitext(nome)[1]], os.path.getsize(arq))
            while b := f.read(1 << 18): self.wfile.write(b)

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        if self.path == "/erro" and 0 < n <= 3000:
            self.server.contar(self.rfile.read(n).decode("utf-8", "replace"))
            return self.responder("text/plain", 0)
        if self.path not in ("/entrar", "/login.php") or not 0 < n <= 10_000: return self.send_error(400)
        c = http.client.HTTPConnection("127.0.0.1", self.server.entrada, timeout=60)
        c.request("POST", self.path, self.rfile.read(n), {"Content-Type": "application/json"})
        b = c.getresponse().read(); c.close()
        self.responder("application/json", len(b)); self.wfile.write(b)

    def jogo(self):
        # So a nossa propria pagina pode abrir a ponte
        if (self.headers.get("Origin") or "").split("://")[-1] != self.headers.get("Host"): return self.send_error(403)
        chave = base64.b64encode(hashlib.sha1((self.headers["Sec-WebSocket-Key"] + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
        self.wfile.write(("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: "
                          f"{chave}\r\nSec-WebSocket-Protocol: binary\r\n\r\n").encode())
        self.close_connection = True
        # Uma thread so cuida dos dois lados: conexao HTTPS nao aceita leitura e escrita ao mesmo tempo
        nav, srv, buf = self.connection, socket.create_connection(("127.0.0.1", self.server.jogo), 10), bytearray()
        for s in (nav, srv): s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        def mandar(op, d):
            n = len(d)
            cab = bytes([0x80 | op, n]) if n < 126 else bytes([0x80 | op, 126]) + struct.pack(">H", n)
            nav.settimeout(20); nav.sendall(cab + d)
        try:
            while True:
                prontos = select.select([nav, srv], [], [])[0]
                if srv in prontos:
                    d = srv.recv(60000)
                    if not d: return mandar(8, b"")
                    mandar(2, d)
                # Sempre esvazia o lado do navegador: o HTTPS pode guardar dados que o select nao ve
                nav.settimeout(0)
                while True:
                    try: d = nav.recv(65536)
                    except (ssl.SSLWantReadError, BlockingIOError): break
                    if not d: return
                    buf += d
                while len(buf) >= 6:
                    a, b = buf[0], buf[1]
                    n, i = b & 127, 2
                    if n == 127 or not b & 128: return
                    if n == 126: n, i = struct.unpack(">H", buf[2:4])[0], 4
                    if len(buf) < i + 4 + n: break
                    m, d = bytes(buf[i:i + 4]), bytes(buf[i + 4:i + 4 + n])
                    del buf[:i + 4 + n]
                    d = (int.from_bytes(d, "big") ^ int.from_bytes((m * (n // 4 + 1))[:n], "big")).to_bytes(n, "big")
                    op = a & 15
                    if op == 8: return
                    if op == 9: mandar(10, d)
                    elif op in (0, 2): srv.sendall(d)
        except OSError: pass
        finally: srv.close()

class Servidor(ThreadingHTTPServer):
    daemon_threads, tls = True, None
    def finish_request(self, s, quem):
        # O aperto de mao do HTTPS acontece na thread de cada visita, para uma lenta nao travar as outras
        if self.tls:
            s.settimeout(15)
            try: s = self.tls.wrap_socket(s, server_side=True)
            except OSError: return
        super().finish_request(s, quem)
        if self.tls:
            try: s.close()
            except OSError: pass
    def handle_error(self, *a): pass

def ligar(porta, site, itens, cartaz, ip="127.0.0.1", certificado=None, entrada=8088, jogo=7172, contar=lambda t: None):
    """certificado = (arquivo .crt, arquivo .key) liga o HTTPS, que o celular exige. cartaz() diz qual mundo esta aberto."""
    s = Servidor((ip, porta), H)
    s.site, s.itens, s.cartaz, s.entrada, s.jogo, s.contar = site, itens, cartaz, entrada, jogo, contar
    if certificado:
        s.tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        s.tls.load_cert_chain(*certificado)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s
