"""Junta o OTClient para navegador (pasta motor) com os arquivos do cliente instalado neste PC.
O pacote pronto tem os graficos do jogo: e feito em cada PC, para uso na rede de casa, e nunca distribuido."""
import hashlib, json, os, re, shutil, sys
import npcs
S = os.path.dirname(os.path.abspath(__file__))


def montar(raiz, site, motor=os.path.join(S, "motor"), avisar=lambda p: None):
    """avisar recebe quanto ja foi feito, de 0 a 100."""
    jogo, base = os.path.join(raiz, "cliente"), motor
    shutil.rmtree(site, ignore_errors=True)
    os.makedirs(site)
    extra = {"/modules/client_hostserver/hostserver.lua": "web_hostserver.lua", "/modules/client_hostserver/hostserver.otmod": "web_hostserver.otmod"}
    arquivos, pastas, pos = [], [], 0
    def por(nome, dados):
        nonlocal pos
        saida.write(dados); arquivos.append({"filename": nome, "start": pos, "end": pos + len(dados)}); pos += len(dados)
    lista = []
    for topo in ("data", "modules", "mods"):
        for d, ds, fs in os.walk(os.path.join(jogo, topo)):
            ds.sort()
            rel = "/" + os.path.relpath(d, jogo).replace("\\", "/")
            if rel.startswith(("/data/sounds", "/data/celular")): continue
            pastas.append(rel)
            for f in sorted(fs):
                nome = rel + "/" + f
                if nome.startswith("/modules/client_hostserver/") or f.startswith(("minimap-", "satellite-")) or f.endswith(".ogg"): continue
                lista.append((nome, os.path.join(d, f)))
    with open(os.path.join(site, "otclient.data"), "wb") as saida:
        for i, (nome, caminho) in enumerate(lista):
            por(nome, open(caminho, "rb").read())
            avisar(90 * (i + 1) // len(lista))
        for nome, f in extra.items(): por(nome, open(os.path.join(S, f), "rb").read())
        por("/modules/client_hostserver/hud.lua", open(os.path.join(S, "hud.lua"), "rb").read())
        por("/modules/client_hostserver/barras.lua", open(os.path.join(jogo, "modules", "client_hostserver", "barras.lua"), "rb").read())
        sabem = npcs.ler(os.path.join(raiz, "servidor"))
        for nome, d in (("/npcs.json", sabem), ("/lugares.json", npcs.lugares(os.path.join(raiz, "servidor"), sabem))):
            por(nome, json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode())
        por("/modules/client_hostserver/corpos.lua", ("CORPOS = {}\nfor n, l in ipairs({{%s},{%s}}) do for _, id in ipairs(l) do CORPOS[id] = n end end\n" % tuple(",".join(map(str, l)) for l in npcs.corpos(os.path.join(raiz, "servidor")))).encode())
        por("/init.lua", b"dofile('/kaleria_web.lua')\n" + open(os.path.join(jogo, "init.lua"), "rb").read())
        por("/otclientrc.lua", b"print 'Startup done :]'\n")
    avisar(95)
    js = open(os.path.join(base, "otclient.js"), encoding="utf-8").read()
    js = re.sub(r'(Module\["FS_createPath"\]\("[^"]*","[^"]*",true,true\);?)+', "\0", js)
    assert js.count("\0") == 1
    js = js.replace("\0", "".join('Module["FS_createPath"](%s,%s,true,true);' % (json.dumps(os.path.dirname(p)), json.dumps(os.path.basename(p))) for p in pastas))
    a = js.index("{files:["); b = js.index("})", a)
    js = js[:a] + "{files:" + json.dumps(arquivos, separators=(",", ":")) + f',remote_package_size:{pos},package_uuid:"' + hashlib.sha256(open(os.path.join(site, "otclient.data"), "rb").read()).hexdigest() + '"' + js[b:]
    # O canvas tem mais pontos que a tela do aparelho (Module.escala); os toques e cliques acompanham
    troca = (("HEAPF64[width>>3]=rect.width;HEAPF64[height>>3]=rect.height", "HEAPF64[width>>3]=rect.width*(Module.escala||1);HEAPF64[height>>3]=rect.height*(Module.escala||1)"),
             ("var fillMouseEventData=(eventStruct,e,target)=>{", "var fillMouseEventData=(eventStruct,e,target)=>{const k_=Module.escala||1;"),
             ("HEAP32[idx+4]=e.clientX;HEAP32[idx+5]=e.clientY", "HEAP32[idx+4]=e.clientX*k_;HEAP32[idx+5]=e.clientY*k_"),
             ("HEAP32[idx+10]=e.clientX-(rect.left|0);HEAP32[idx+11]=e.clientY-(rect.top|0)", "HEAP32[idx+10]=(e.clientX-(rect.left|0))*k_;HEAP32[idx+11]=(e.clientY-(rect.top|0))*k_"),
             ("HEAP32[idx32+8]=t.clientX-(targetRect.left|0);HEAP32[idx32+9]=t.clientY-(targetRect.top|0)", "HEAP32[idx32+8]=(t.clientX-(targetRect.left|0))*(Module.escala||1);HEAP32[idx32+9]=(t.clientY-(targetRect.top|0))*(Module.escala||1)"))
    for velho, novo in troca:
        assert js.count(velho) == 1, (js.count(velho), velho)
        js = js.replace(velho, novo)
    open(os.path.join(site, "otclient.js"), "w", encoding="utf-8", newline="\n").write(js)
    shutil.copy(os.path.join(base, "otclient.wasm"), site)
    for f in ("index.html", "hud.css", "hud.js", "logo.png", "icone.png"): shutil.copy(os.path.join(S, f), site)
    shutil.copy(os.path.join(jogo, "data", "images", "background.png"), os.path.join(site, "fundo.png"))
    return len(arquivos), pos


if __name__ == "__main__":  # uso: montar_web.py <raiz do projeto> <pasta de saida>
    print("%d arquivos, %.1f MB" % (lambda r: (r[0], r[1] / 1e6))(montar(sys.argv[1], sys.argv[2])))
