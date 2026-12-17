"""Tudo que escrevemos no jogo, em portugues e ingles. O codigo fica em portugues; aqui vai a traducao.
Gera hostserver_en.otui e textos.lua. Uso: python textos.py (gerar_arte.py tambem chama)."""
import os
import re

import pix

PASTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cliente", "modules", "client_hostserver")

# Botoes e titulos, que sao imagens
ARTE = {
    "Meus mundos": "My worlds", "Jogar com amigos": "Play with friends", "Sair": "Quit", "Voltar ao mundo": "Back to the world",
    "Salvar e fechar o mundo": "Save and close the world", "Chamar amigos": "Invite friends", "Voltar": "Back", "Novo": "New",
    "Jogar": "Play", "Criar": "Create", "Entrar": "Join", "Colar": "Paste", "Knight": "Knight", "Paladin": "Paladin",
    "Sorcerer": "Sorcerer", "Druid": "Druid", "Masculino": "Male", "Feminino": "Female", "Abrir": "Open", "Parar": "Stop", "Copiar código": "Copy code",
    "Só abrir, sem entrar no jogo": "Just open it, without playing here",
    "Copiar link": "Copy link",
    "Liberar no Windows": "Allow in Windows", "Atualizar para nova versão": "Update to the new version", "Regras": "Rules",
    "Salvar": "Save", "Munição infinita": "Infinite ammo", "Runas infinitas": "Infinite runes", "Potions infinitas": "Infinite potions", "Soul infinito": "Infinite soul",
    "Controle": "Controller", "Voltar ao padrão": "Reset", "Outros países": "International", "Novo mundo": "New world", "Regras do mundo": "World rules", "Entrar com código": "Join with a code",
    "Quem vai jogar?": "Who is playing?", "Novo personagem": "New character", "Só um instante": "Just a moment",
    "Este mundo tem senha": "This world has a password", "Um café pro dev": "A coffee for the dev", "Mundo aberto": "World is open",
}
# Textos do hostserver.otui
TELA = {
    "Não apareceu na lista?": "Not on their list?", "Entrar com código": "Join with a code",
    "Jogar pelo celular": "Play on your phone", "Preparando...": "Getting ready...", "Máximo de jogadores": "Maximum players", "Vazio = sem limite": "Empty = no limit", "Senha": "Password", "Nome do mundo": "World name",
    "Gold inicial": "Starting gold", "1 é o normal.": "1 is normal.", "Ataque": "Attack", "Vida": "Health", "Código do convite": "Invite code",
    "Nome": "Name", "Vocação": "Vocation", "Sexo": "Sex", "até 999": "up to 999", "até 99": "up to 99", "até 5": "up to 5",
    "Pix (Brasil)": "Pix (Brazil only)", "Aponte a câmera": "Scan it with", "do app do banco.": "your bank app.",
}
IGUAIS = {"?", "XP", "Loot", "Skill", "Mana"}
# Textos do hostserver.lua, do kaleria.py e do nucleo.py
MENSAGENS = {
    "Aberto": "Open", "Com senha": "Password", "Cheio": "Full", "Fechado": "Closed", "hoje": "today",
    "Você ainda não jogou aqui": "You haven't played here yet", " jogando": " playing",
    "Nenhum mundo aberto na sua rede.": "No open worlds on your network.", "Meu Mundo": "My World",
    "  (copiar de ": "  (copy from ",
    "Pronto! No outro PC, abra o jogo, clique em\nJogar com amigos e escolha ": "Done! On the other PC, open the game, click\nPlay with friends and pick ",
    "Seus amigos vão ver o mundo na lista deles,\nna mesma rede que você.": "Your friends will see the world on their list,\non the same network as you.",
    "No outro PC, clique em Entrar com código:": "On the other PC, click Join with a code:",
    "Este PC está sem rede.\nConecte no Wi-Fi e clique\nem Parar e em Abrir.": "This PC is offline.\nConnect to Wi-Fi, then\nclick Stop and Open.", "Senha (se quiser)": "Password (optional)",
    "Código copiado!": "Code copied!", "Link copiado!": "Link copied!", "Senha errada. Tente de novo:": "Wrong password. Try again:",
    "Abra o mundo e aponte\na câmera do celular\npara o código que vai\naparecer aqui.": "Open the world and point\nyour phone's camera at\nthe code that will\nshow up here.",
    "Na primeira vez demora\nalguns segundos.": "The first time takes\na few seconds.",
    "O celular não ficou pronto.\nClique em Parar e depois\nem Abrir.": "Phones aren't ready.\nClick Stop, then Open.",
    "Aponte a câmera. No aviso\nde segurança, toque em\ndetalhes e continue.": "Scan the code. On the\nsecurity warning, tap\ndetails and continue.",
    "Chamar amigos para este mundo": "Invite friends to this world",
    # controle
    "Controle": "Controller", "Trocar os botões do controle": "Change the controller buttons",
    "Ligue o controle no cabo ou no Bluetooth.": "Connect your controller by cable or Bluetooth.",
    "Clique em um botão para trocar o que ele faz.": "Click a button to change what it does.",
    "Quadrado": "Square", "Triângulo": "Triangle", "Bolinha": "Circle",
    "Seta cima": "D-pad up", "Seta direita": "D-pad right", "Seta baixo": "D-pad down", "Seta esquerda": "D-pad left",
    "Próximo alvo": "Next target", "Clique": "Click", "Clique direito": "Right click", "Nada": "Nothing",
    # programa
    "Não achei letra de unidade livre. Mova a pasta para um caminho curto, como C:\\Kaleria.": "No free drive letter. Move the folder to a short path, such as C:\\Kaleria.",
    "Este PC não tem os arquivos do banco, então ele só pode entrar no mundo dos outros.": "This PC is missing the database files, so it can only join other people's worlds.",
    "Código inválido. Ele tem 16 letras e números, como ABCD-EFGH-IJKL-MNOP.": "Invalid code. It has 16 letters and numbers, like ABCD-EFGH-IJKL-MNOP.",
    "Login inválido. Use só letras e números, sem espaço.": "Invalid login. Use only letters and numbers, no spaces.",
    "Já existe um mundo aberto neste PC.": "There is already an open world on this PC.",
    "O banco não ligou. Veja o arquivo banco.log na pasta do mundo.": "The database didn't start. See banco.log in the world's folder.",
    "Personagem não encontrado.": "Character not found.",
    "Este personagem veio de uma versão diferente do launcher.": "This character came from a different version of the game.",
    "Nome de personagem inválido.": "Invalid character name.",
    "Já existem personagens demais com esse nome neste mundo.": "Too many characters already have this name in this world.",
    "O arquivo do personagem está corrompido.": "The character file is corrupted.",
    "Nome inválido. Use só letras e espaço, de 2 a 28 letras.": "Invalid name. Use only letters and spaces, 2 to 28 letters.",
    "Vocação inválida.": "Invalid vocation.",
    "Já existe um personagem com esse nome neste mundo.": "This name is already taken in this world.",
    "Identidade inválida.": "Invalid identity.",
    "Esse código não vale mais. Peça o código atual para quem está hospedando.": "This code has expired. Ask the host for the current one.",
    "Esse jogador já existe neste mundo, vindo de outro PC.": "This player already exists in this world, from another PC.",
    "Você ainda não tem personagem neste mundo. Crie um ou leve o seu.": "You have no character in this world yet. Create one or bring yours.",
    "Não achei o mundo.\n\nEle está aberto? Vocês estão na mesma rede?\nO host já clicou em Liberar no Windows?": "World not found.\n\nIs it open? Are you on the same network?\nHas the host clicked Allow in Windows?",
    "Este mundo usa uma versão antiga do jogo. Peça para o host atualizar.": "This world runs an old version of the game. Ask the host to update.",
    "Não achei esse mundo.": "World not found.",
    "Nome de mundo inválido. Use só letras sem acento, números e espaço.": "Invalid world name. Use only plain letters, numbers and spaces.",
    "Abrindo o mundo salvo...": "Opening the saved world...", "Carregando o mapa...": "Loading the map...",
    "O servidor fechou sozinho. Veja o servidor.log na pasta do mundo.": "The server closed by itself. See servidor.log in the world's folder.",
    "Fechando um mundo que ficou aberto...": "Closing a world that was left open...",
    "Um mundo ficou aberto neste PC e não fechou. Reinicie o computador e tente de novo.": "A world was left open on this PC and won't close. Restart the computer and try again.",
    "Use uma senha sem acentos, com até 28 letras.": "Use a password with plain characters, up to 28.",
    "O máximo de jogadores vai de 2 a 999, contando com você.\n\nDeixe vazio para não ter limite.": "Maximum players goes from 2 to 999, including you.\n\nLeave it empty for no limit.",
    "O GM deste mundo foi criado em outro PC.": "This world's GM was created on another PC.",
    "Esse mundo ainda não foi aberto para amigos.\n\nPeça para o dono clicar em Chamar amigos.": "This world isn't open to friends yet.\n\nAsk the owner to click Invite friends.",
    "Salvando o mundo...": "Saving the world...", "O servidor não respondeu e foi encerrado.": "The server didn't respond and was closed.",
    "Não consegui baixar a atualização.\n\nVeja sua internet e tente de novo.": "Couldn't download the update.\n\nCheck your internet and try again.",
    "Esse mundo está fechado agora.": "This world is closed right now.", "Entrando no mundo...": "Entering the world...",
    "Feche primeiro o mundo que está aberto.": "Close the open world first.", "Você já tem um mundo com esse nome.": "You already have a world with this name.",
    "Abrindo o mundo...": "Opening the world...", "Salve e feche o mundo primeiro.": "Save and close the world first.",
    "Salvando as regras...": "Saving the rules...", "Procurando o mundo...": "Looking for the world...",
    "Só o dono entra como GM, com o mundo aberto.": "Only the owner can enter as GM, with the world open.",
    "Não achei a cópia desse personagem.": "Couldn't find this character's copy.", "Entrando...": "Entering...",
    "Criando personagem...": "Creating character...", "Abrindo para amigos...": "Opening to friends...",
    "Preparando o jogo...": "Getting the game ready...",
    "Não consegui baixar o mapa e os gráficos.\n\nVeja sua internet e o espaço no disco e tente de novo.": "Couldn't download the map and graphics.\n\nCheck your internet and disk space, then try again.",
    "Baixando a atualização...": "Downloading the update...", "Senha errada.": "Wrong password.", "Este mundo tem senha.": "This world has a password.",
    "Erro interno no mundo do host.": "Internal error in the host's world.",
}
# Mensagens com um pedaco que muda: padrao de Lua -> traducao
PADROES = {
    r"^Esse mundo está cheio%. O limite é de (%d+) jogadores%.$": "This world is full. The limit is %1 players.",
    r"^Baixando o mapa e os gráficos: (%d+)%%%.\nSó na primeira vez%.$": "Downloading the map and graphics: %1%%.\nOnly the first time.",
    r"^Baixando a atualização: (%d+)%%$": "Downloading the update: %1%%",
    r"^O celular não vai funcionar agora: (.*)$": "Phones won't work right now: %1",
    r"^Erro inesperado: (.*)$": "Unexpected error: %1",
}


def _lua(t):
    return "'" + t.replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n") + "'"


def gerar():
    with open(os.path.join(PASTA, "hostserver.otui"), encoding="cp1252", newline="") as f:
        t = f.read()

    def trocar(m):
        return m[1] + (m[2] if m[2] in IGUAIS else TELA[m[2]])  # KeyError = faltou traduzir
    t = re.sub(r"(?m)^(\s+text: )(.+)$", trocar, t).replace("/images/hostserver/", "/images/hostserver/en/").replace("/en/logo", "/logo").replace("/en/pix", "/pix")
    with open(os.path.join(PASTA, "hostserver_en.otui"), "w", encoding="cp1252", newline="") as f:
        f.write("// Gerado por ferramentas/textos.py a partir do hostserver.otui. Nao edite aqui.\n" + t)
    todas = MENSAGENS
    with open(os.path.join(PASTA, "textos.lua"), "w", encoding="cp1252", newline="\n") as f:
        f.write("-- Gerado por ferramentas/textos.py. Nao edite aqui.\n"
                f"PIX = {_lua(pix.texto_pix())}\n\nINGLES = {{\n"
                + "".join(f"    [{_lua(a)}] = {_lua(b)},\n" for a, b in todas.items()) + "}\n\nPADROES = {\n"
                + "".join(f"    {{ {_lua(a)}, {_lua(b)} }},\n" for a, b in PADROES.items()) + "}\n")


if __name__ == "__main__":
    gerar()
