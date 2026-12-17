"""Le os NPCs do servidor e diz, de cada um, quais palavras comuns ele entende (loja, banco, missao, viagem...)."""
import glob, json, os, re, sys
# Palavras que todo jogador de Tibia conhece, na ordem em que viram botao. Segredo de quest fica de fora de proposito.
PALAVRAS = ["mission", "quest", "task", "report", "addon", "outfit", "promotion", "spells", "heal", "blessings", "blessing", "twist of fate", "sail", "passage", "job", "help"]

def ler(servidor):
    fim = {}
    for f in sorted(glob.glob(os.path.join(servidor, "data-otservbr-global", "npc", "**", "*.lua"), recursive=True)):
        t = open(f, encoding="utf-8", errors="replace").read()
        nome = re.search(r'internalNpcName\s*=\s*"([^"]+)"', t)
        if not nome: continue
        t = re.sub(r"--\[\[.*?\]\]|--[^\n]*", "", t, flags=re.S)
        ditas = {p.lower() for grupo in re.findall(r"add\w*Keyword\(\{([^}]*)\}", t) for p in re.findall(r'"([^"]+)"', grupo)}
        ditas |= {p.lower() for p in re.findall(r'MsgContains\(message(?::lower\(\))?, ?"([^"]+)"', t)}
        ditas |= {"promotion" for p in ditas if p.startswith("promot")}
        d = {}
        if re.search(r"npcConfig\.shop\w*\s*=\s*\{\s*\{|openShopWindow|itemsTable", t): d["l"] = 1
        if "parseBank(" in t: d["b"] = 1
        if "addSpellKeyword" in t: ditas.add("spells")
        if v := list(dict.fromkeys(p.lower() for p in re.findall(r'addTravelKeyword\("([^"]+)"', t))): d["v"] = v
        if k := [p for p in PALAVRAS if p in ditas and not (v and p in ("sail", "passage")) and not (p == "blessing" and "blessings" in ditas)]: d["k"] = k
        if d: fim[nome[1]] = d
    return fim

def lugares(servidor, sabem):
    """Onde fica cada NPC, para o minimapa: [nome, x, y, z, tipo]. b = banco, v = viagem, l = loja."""
    t = open(os.path.join(servidor, "data-otservbr-global", "world", "otservbr-npc.xml"), encoding="utf-8", errors="replace").read()
    r = []
    for x, y, z, dentro in re.findall(r'<npc centerx="(\d+)" centery="(\d+)" centerz="(\d+)"[^>]*>(.*?)\n\t</npc>', t, flags=re.S):
        for nome, dx, dy in re.findall(r'<npc name="([^"]+)" x="(-?\d+)" y="(-?\d+)"', dentro):
            s = sabem.get(nome, {})
            r.append([nome, int(x) + int(dx), int(y) + int(dy), int(z), next((k for k in "bvl" if k in s), "")])
    return r

def corpos(servidor):
    """Itens que sao corpo de monstro, frescos e nas fases seguintes ate sumir. O cliente nao sabe dizer isso sozinho."""
    with open(os.path.join(servidor, "data", "items", "items.xml"), encoding="iso-8859-1") as f:
        itens = {int(i): d for i, d in re.findall(r'<item id="(\d+)"[^>]*[^/]>(.*?)</item>', f.read(), flags=re.S)}
    falta, r = set(), set()
    for d, _, fs in os.walk(os.path.join(servidor, "data-otservbr-global", "monster")):
        for a in fs:
            if a.endswith(".lua"):
                with open(os.path.join(d, a), encoding="utf-8", errors="replace") as f:
                    falta.update(map(int, re.findall(r"monster\.corpse = (\d+)", f.read())))
    novos = set(falta)
    while falta:
        i = falta.pop()
        if i in r or i not in itens or "containersize" not in itens[i].lower():
            continue
        r.add(i)
        falta.update(map(int, re.findall(r'key="decayTo" value="(\d+)"', itens[i])))
    return sorted(novos & r), sorted(r - novos)

if __name__ == "__main__":
    n = ler(sys.argv[1])
    print(len(n), len(json.dumps(n, separators=(",", ":"))), {k: n.get(k) for k in ("Naji", "Quentin", "Captain Bluebear", "Rashid", "Sam", "Frodo", "Gregor", "Muriel", "Xodet", "King Tibianus", "Tothdral", "Haroun")})
