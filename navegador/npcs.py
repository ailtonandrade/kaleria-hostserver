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

if __name__ == "__main__":
    n = ler(sys.argv[1])
    print(len(n), len(json.dumps(n, separators=(",", ":"))), {k: n.get(k) for k in ("Naji", "Quentin", "Captain Bluebear", "Rashid", "Sam", "Frodo", "Gregor", "Muriel", "Xodet", "King Tibianus", "Tothdral", "Haroun")})
