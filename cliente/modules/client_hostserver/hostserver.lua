-- Tela inicial do Kaleria HostServer. Uma decisao por tela, como no Minecraft.
-- Conversa com o programa escondido (kaleria.py), que liga o servidor e copia personagens.
local janela, botao, convidar, porta, token, evento, mostrarOriginal, sairOriginal, listaOriginal, entrando, fotografia, visita, aqui
local salvando, espaco, cafe, idioma, controle, controleCanto, controleBotao
-- Pagina de doacao para fora do Brasil (Ko-fi, PayPal...). Vazio = o botao nao aparece
local DOAR_FORA = ''
local tela, telaAntes, vocacao, sexo, pedido = 'menu', 'menu', 4, 1, 0
local estado, pronto = { ocupado = false, aberto = '', mundos = {}, outros = {}, versaoNova = '', celular = { qr = '', preparando = false, feito = 0 }, controle = { tipo = '', botoes = {}, mapa = {} } }, false

local VOCACOES = { 'Sorcerer', 'Druid', 'Paladin', 'Knight', 'Sorcerer', 'Druid', 'Paladin', 'Knight' }
local TELAS = { 'mundos', 'amigos', 'senha', 'novomundo', 'codigo', 'personagens', 'novopersonagem', 'espera', 'cafe' }

-- As telas existem em portugues e ingles (textos.lua); os outros idiomas do cliente usam o ingles
local ingles = false
local function T(t)
    if not ingles or INGLES[t] then return ingles and INGLES[t] or t end
    for _, p in ipairs(PADROES) do
        local novo, achou = t:gsub(p[1], p[2])
        if achou > 0 then return novo end
    end
    return t
end
local function arte(nome) return '/images/hostserver/' .. (ingles and 'en/' or '') .. nome end

local function w(id) return janela:recursiveGetChildById(id) end

-- O programa responde em UTF-8 e as fontes do cliente usam Latin-1
local function latin(t)
    return (tostring(t or ''):gsub('\194([\128-\191])', '%1'):gsub('\195([\128-\191])', function(c) return string.char(c:byte() + 64) end))
end

local function cantos()
    local mostrar = janela:isVisible() and tela == 'menu'
    if cafe then cafe:setVisible(mostrar) end
    if idioma then idioma:setVisible(mostrar) end
    if controleCanto then controleCanto:setVisible(mostrar) end
end

local function desenharMenu()
    local aberto = estado.aberto ~= ''
    for _, id in ipairs({ 'meusmundos', 'amigos', 'sair' }) do w(id):setVisible(tela == 'menu' and not aberto) end
    for _, id in ipairs({ 'voltarmundo', 'convidar', 'fecharmundo' }) do w(id):setVisible(tela == 'menu' and aberto) end
    w('atualizar'):setVisible(tela == 'menu' and not aberto and estado.versaoNova ~= '')
    cantos()
end

local function listar(id, itens, aoJogar)
    local lista = w(id)
    lista:destroyChildren()
    for _, item in ipairs(itens) do
        local linha = g_ui.createWidget('HSItem', lista)
        linha:getChildById('nome'):setText(latin(item.texto))
        linha:getChildById('detalhe'):setText(latin(item.detalhe))
        linha.dados = item.dados
        linha.onDoubleClick = aoJogar
    end
    local primeiro = lista:getChildByIndex(1)
    if primeiro then lista:focusChild(primeiro, MouseFocusReason) end
end

-- Regras do mundo: o maximo de cada uma. O programa confere de novo
local REGRAS = { xp = 999, loot = 999, skill = 999, ataque = 5, vida = 99, mana = 99, ouro = 99999 }
local INFINITOS = { 'municao', 'runas', 'potions', 'soul' }

local function lerRegras()
    local r = {}
    for _, nome in ipairs(INFINITOS) do r[nome] = w('infinito_' .. nome):isOn() end
    for nome in pairs(REGRAS) do r[nome] = tonumber(w('regra_' .. nome):getText()) end
    return r
end

local ESTADOS = { aberto = { 'Aberto', '#8fdc7a' }, senha = { 'Com senha', '#e8bc62' }, cheio = { 'Cheio', '#e07a6a' }, fechado = { 'Fechado', '#7d879c' }, meu = { '', '#ffffff' } }

local function dia(quando)
    if quando == 0 then return '' end
    local d = os.date('%d/%m', quando)
    return d == os.date('%d/%m') and T('hoje') or d
end

-- Tabela de mundos, com a ultima foto do meu personagem em cada um
local function listarMundos(id, mundos, aoJogar)
    local lista, focado = w(id), nil
    local antes = lista:getFocusedChild()
    antes = antes and antes.dados.id .. antes.dados.nome
    lista:destroyChildren()
    for _, m in ipairs(mundos) do
        local linha = g_ui.createWidget('HSMundo', lista)
        linha.dados, linha.onDoubleClick = m, aoJogar
        linha:getChildById('nome'):setText(latin(m.nome))
        linha:getChildById('detalhe'):setText(m.personagem ~= '' and latin(m.personagem) .. ', level ' .. m.level or T('Você ainda não jogou aqui'))
        local e = ESTADOS[m.estado]
        linha:getChildById('estado'):setText(T(e[1]))
        linha:getChildById('estado'):setColor(e[2])
        linha:getChildById('extra'):setText(m.jogadores >= 0 and m.jogadores .. (m.maximo > 0 and '/' .. m.maximo or '') .. T(' jogando') or dia(m.quando))
        if m.foto:match('^[%w_]+%.png$') and g_resources.fileExists('/' .. m.foto) then
            local foto = linha:recursiveGetChildById('foto')
            foto:setImageSource('/' .. m.foto)
            local l, a = foto:getImageTextureWidth(), foto:getImageTextureHeight()
            if l >= 184 and a >= 104 then
                foto:setImageClip({ x = math.floor((l - 184) / 2), y = math.floor((a - 104) / 2), width = 184, height = 104 })
            end
            linha:recursiveGetChildById('semfoto'):hide()
        end
        if m.id .. m.nome == antes then focado = linha end
    end
    focado = focado or lista:getChildByIndex(1)
    if focado then lista:focusChild(focado, MouseFocusReason) end
end

local function listarAmigos()
    listarMundos('listaAmigos', estado.outros, visitarMundo)
    w('amigosVazio'):setText(#estado.outros == 0 and T('Nenhum mundo aberto na sua rede.') or '')
    w('entrarAmigo'):setEnabled(#estado.outros > 0)
end

-- O mesmo painel cria um mundo e muda as regras de um que ja existe
local function abrirRegras(mundo)
    w('painel_novomundo'):setImageSource(arte('painel_' .. (mundo and 'regras' or 'novomundo')))
    w('nomeMundo'):setText(mundo and mundo.nome or T('Meu Mundo'))
    w('nomeMundo'):setEditable(not mundo)
    w('criarMundo'):setVisible(not mundo)
    w('salvarRegras'):setVisible(mundo ~= nil)
    for nome in pairs(REGRAS) do w('regra_' .. nome):setText(tostring(mundo and mundo.regras[nome] or nome == 'ouro' and 0 or 1)) end
    for _, nome in ipairs(INFINITOS) do w('infinito_' .. nome):setOn(mundo ~= nil and mundo.regras[nome]) end
end

function ir(para)
    if para == 'mundos' then
        if #estado.mundos == 0 then
            para = 'novomundo'
            abrirRegras()
        end
        listarMundos('listaMundos', estado.mundos, jogarMundo)
    elseif para == 'amigos' then
        listarAmigos()
    elseif para == 'personagens' then
        local itens = {}
        for _, p in ipairs(estado.sala.personagens) do
            local d = T(VOCACOES[p.voc] or '') .. ', level ' .. p.level
            if p.gm then d = 'GOD' end
            if p.de ~= '' then d = d .. T('  (copiar de ') .. p.de .. ')' end
            itens[#itens + 1] = { texto = p.nome, detalhe = d, dados = p }
        end
        if #itens == 0 then para = 'novopersonagem' end
        listar('listaPersonagens', itens, jogarPersonagem)
    end
    if tela ~= 'espera' then telaAntes = tela end
    tela = para
    for _, t in ipairs(TELAS) do w('painel_' .. t):setVisible(t == para) end
    desenharMenu()
    local campo = ({ novomundo = 'nomeMundo', codigo = 'campoCodigo', senha = 'campoSenha', novopersonagem = 'nomePersonagem' })[para]
    if campo then w(campo):focus() end
end

local function entrarNoJogo(r)
    local login = g_ui.getRootWidget():recursiveGetChildById('enterGame')
    login:getChildById('accountNameTextEdit'):setText(r.login)
    login:getChildById('accountPasswordTextEdit'):setText(r.senha)
    login:getChildById('serverHostTextEdit'):setText('http://' .. r.ip .. '/login.php')
    login:getChildById('serverPortTextEdit'):setText('8088')
    login:getChildById('httpLoginBox'):setChecked(true)
    aqui = r.id ~= '' and r.id or nil
    janela:hide()
    entrando = true
    EnterGame.doLogin()

    -- Ja escolheu o personagem na nossa tela: pula a lista padrao
    local tentativas = 0
    local function escolher()
        tentativas = tentativas + 1
        if g_game.isOnline() or tentativas > 150 then return end
        if not CharacterList.isVisible() then return scheduleEvent(escolher, 200) end
        local lista = g_ui.getRootWidget():recursiveGetChildById('charactersWindow'):getChildById('characters')
        for _, linha in ipairs(lista:getChildren()) do
            if linha.characterName == r.nome then
                lista:focusChild(linha, KeyboardFocusReason)
                entrando = false
                return CharacterList.doLogin()
            end
        end
    end
    scheduleEvent(escolher, 200)
end

-- Janela "Chamar amigos", igual dentro do jogo e no menu
-- Barra do celular: desliza ate o numero que o programa informou, com um brilho que passa enquanto trabalha
local girando, cheio, passo = nil, 0, 0
local verCodigo = false -- o codigo so aparece para quem nao achou o mundo na lista
local copiou = { link = 0, codigo = 0 } -- ate quando mostrar o aviso de copiado
local function andarBarra()
    girando = nil
    local cel = estado.celular
    if not convidar or not convidar:isVisible() or not cel.preparando then
        cheio = 0
        return
    end
    cheio = math.min(100, math.max(cheio + (cel.feito - cheio) * 0.25, 1))
    passo = passo + 4
    local q, largo = convidar:getChildById('preparo'), math.floor(145 * cheio / 100)
    q:getChildById('porcento'):setText(math.floor(cheio + 0.5) .. '%')
    q:getChildById('barra'):setWidth(math.max(1, largo))
    q:getChildById('brilho'):setVisible(largo > 12)
    q:getChildById('brilho'):setMarginLeft(20 + passo % math.max(1, largo - 11))
    girando = scheduleEvent(andarBarra, 40)
end

local function desenharConvidar()
    if botao then botao:setImageSource(arte('lateral_' .. (estado.publico and 'aberto' or 'fechado'))) end
    if not convidar or not convidar:isVisible() then return end
    local function c(id) return convidar:getChildById(id) end
    local aberto = estado.publico
    c('frase'):setText(aberto and T('Pronto! No outro PC, abra o jogo, clique em\nJogar com amigos e escolha ') .. estado.aberto .. '.'
        or T('Seus amigos vão ver o mundo na lista deles,\nna mesma rede que você.'))
    c('rotulo'):setText(T(aberto and g_clock.millis() < copiou.codigo and 'Código copiado!' or aberto and 'No outro PC, clique em Entrar com código:' or 'Senha (se quiser)'))
    -- So quando muda: trocar o texto tiraria a selecao de quem esta copiando
    local function escrever(id, t) if c(id):getText() ~= t then c(id):setText(t) end end
    escrever('codigo', estado.codigo)
    for _, id in ipairs({ 'codigo', 'copiar' }) do c(id):setVisible(aberto and verCodigo) end
    c('rotulo'):setVisible(not aberto or verCodigo)
    c('semLista'):setVisible(aberto and not verCodigo)
    c('parar'):setVisible(aberto)
    for _, id in ipairs({ 'senha', 'abrir', 'maximo', 'rotuloMaximo', 'dica' }) do c(id):setVisible(not aberto) end
    c('liberar'):setVisible(aberto and not estado.rede)
    local cel = aberto and estado.celular or { qr = '' }
    c('qr'):setVisible(cel.qr ~= '')
    if cel.qr ~= '' and c('qr').nome ~= cel.qr then
        c('qr').nome = cel.qr
        c('qr'):setImageSource('/celular/' .. cel.qr)
    end
    c('preparo'):setVisible(cel.preparando == true)
    if cel.preparando and not girando then andarBarra() end
    c('dicaCelular'):setMarginTop((cel.qr ~= '' or cel.preparando) and (cel.qr ~= '' and 340 or 268) or 84)
    c('linkCelular'):setVisible(cel.qr ~= '')
    c('copiarLink'):setVisible(cel.qr ~= '')
    -- Na tela vai so o endereco, curto para digitar; o botao copia inteiro, com o convite que dispensa a senha
    if cel.qr ~= '' then escrever('linkCelular', (cel.link:gsub('/#.*', ''))) end
    c('rotuloCelular'):setText(T(g_clock.millis() < copiou.link and 'Link copiado!' or 'Jogar pelo celular'))
    c('dicaCelular'):setText(T(cel.preparando and 'Na primeira vez demora\nalguns segundos.'
        or cel.qr ~= '' and 'Aponte a câmera. No aviso\nde segurança, toque em\ndetalhes e continue.'
        or estado.semRede and 'Este PC está sem rede.\nConecte no Wi-Fi e clique\nem Parar e em Abrir.'
        or aberto and 'O celular não ficou pronto.\nClique em Parar e depois\nem Abrir.'
        or 'Abra o mundo e aponte\na câmera do celular\npara o código que vai\naparecer aqui.'))
end

function abrirConvidar()
    if not convidar then
        convidar = g_ui.createWidget('HSConvidar', g_ui.getRootWidget())
        local function c(id) return convidar:getChildById(id) end
        c('fechar').onClick = function() convidar:hide() end
        c('semLista').onClick = function() verCodigo = true desenharConvidar() end
        c('parar').onClick = function() enviar('parar') end
        c('abrir').onClick = function() enviar('chamar', { chave = c('senha'):getText(), maximo = c('maximo'):getText() }) end
        c('liberar').onClick = function() enviar('liberar') end
        c('copiar').onClick = function()
            g_window.setClipboardText(estado.codigo)
            copiou.codigo = g_clock.millis() + 2000
            desenharConvidar()
        end
        c('copiarLink').onClick = function()
            g_window.setClipboardText(estado.celular.link)
            copiou.link = g_clock.millis() + 2000
            desenharConvidar()
        end
        -- Um clique no campo ja deixa tudo marcado, pronto para Ctrl+C
        for _, id in ipairs({ 'codigo', 'linkCelular' }) do c(id).onClick = function(w) w:selectAll() end end
        c('maximo'):setValidCharacters('0123456789')
        convidar.onEscape = function() convidar:hide() end
    end
    verCodigo = false
    convidar:getChildById('senha'):setText(latin(estado.senhaMundo))
    convidar:getChildById('maximo'):setText(estado.maximo > 0 and tostring(estado.maximo) or '')
    convidar:show()
    convidar:raise()
    convidar:focus()
    if not estado.publico then convidar:getChildById('senha'):focus() end
    desenharConvidar()
    enviar('ver_rede')
end

-- Controle de Xbox ou PlayStation: quem le os botoes e o programa (controle.py); aqui so se escolhe o que cada um faz
local BOTOES = { 'l1', 'l2', 'r1', 'r2', 'sul', 'oeste', 'norte', 'leste', 'cima', 'direita', 'baixo', 'esquerda', 'l3', 'r3', 'select', 'start' }
local NOMES = {
    ps = { l1 = 'L1', l2 = 'L2', r1 = 'R1', r2 = 'R2', sul = 'X', oeste = 'Quadrado', norte = 'Triângulo', leste = 'Bolinha', l3 = 'L3', r3 = 'R3', select = 'Share', start = 'Options' },
    xbox = { l1 = 'LB', l2 = 'LT', r1 = 'RB', r2 = 'RT', sul = 'A', oeste = 'X', norte = 'Y', leste = 'B', l3 = 'LS', r3 = 'RS', select = 'View', start = 'Menu' },
}
local SETAS = { cima = 'Seta cima', direita = 'Seta direita', baixo = 'Seta baixo', esquerda = 'Seta esquerda' }
local FAZ = { espaco = 'Próximo alvo', enter = 'Chat', esc = 'Esc', clique = 'Clique', cliquedireito = 'Clique direito', nada = 'Nada' }
local FAZER = { 'f1', 'f2', 'f3', 'f4', 'f5', 'f6', 'f7', 'f8', 'f9', 'f10', 'f11', 'f12', 'espaco', 'enter', 'esc', 'clique', 'cliquedireito', 'nada' }
local function nomeAcao(a) return FAZ[a] and T(FAZ[a]) or (a or ''):upper() end

local function desenharControle()
    -- Na diagonal o controle aperta duas setas; esta opcao do cliente junta as duas. Liga uma vez so, como o Enter
    if estado.controle.tipo ~= '' and g_game.isOnline() and not g_settings.getBoolean('kaleriaDiagonal', false) then
        g_settings.set('kaleriaDiagonal', true)
        modules.client_options.setOption('smartWalk', true)
    end
    if controleBotao and controleBotao:isVisible() ~= (estado.controle.tipo ~= '') then
        controleBotao:setVisible(estado.controle.tipo ~= '')
        modules.game_mainpanel.reloadMainPanelSizes()
    end
    if not controle or not controle:isVisible() then return end
    local tipo = estado.controle.tipo
    controle:getChildById('aviso'):setText(T(tipo == '' and 'Ligue o controle no cabo ou no Bluetooth.' or 'Clique em um botão para trocar o que ele faz.'))
    local apertado = {}
    for _, b in ipairs(estado.controle.botoes) do apertado[b] = true end
    for _, b in ipairs(BOTOES) do
        local linha = controle:getChildById('pad_' .. b)
        linha:getChildById('nome'):setText(T(SETAS[b] or NOMES[tipo == 'xbox' and 'xbox' or 'ps'][b]))
        linha:getChildById('faz'):setText(nomeAcao(estado.controle.mapa[b]))
        linha:setOn(apertado[b] == true)
    end
end

function abrirControle()
    if not controle then
        controle = g_ui.createWidget('HSControle', g_ui.getRootWidget())
        for i, b in ipairs(BOTOES) do
            local linha = g_ui.createWidget('HSPad', controle)
            linha:setId('pad_' .. b)
            linha:addAnchor(AnchorTop, 'parent', AnchorTop)
            linha:addAnchor(AnchorLeft, 'parent', AnchorLeft)
            linha:setMarginLeft(i <= 8 and 32 or 248)
            linha:setMarginTop(80 + (i - 1) % 8 * 22)
            linha.onClick = function()
                local menu = g_ui.createWidget('PopupMenu')
                for _, a in ipairs(FAZER) do
                    menu:addOption(nomeAcao(a), function() enviar('controle', { botao = b, acao_botao = a }) end)
                end
                menu:display(g_window.getMousePosition())
            end
        end
        controle:getChildById('fechar').onClick = function() controle:hide() end
        controle:getChildById('padrao').onClick = function() enviar('controle', { botao = 'padrao' }) end
        controle.onEscape = function() controle:hide() end
    end
    controle:show()
    controle:raise()
    controle:focus()
    desenharControle()
    enviar('controle')
end

-- Foto do personagem no mapa, para reconhecer o mundo na lista
local function fotografar()
    if not aqui or not g_game.isOnline() then return end
    local jogador = g_game.getLocalPlayer()
    if not jogador then return end
    local arquivo = 'mundo_' .. aqui .. '_' .. token:sub(1, 6) .. os.time() .. '.png'
    if arquivo == fotografia then return end
    local velha
    for _, lista in ipairs({ estado.mundos, estado.outros }) do
        for _, m in ipairs(lista) do if m.id == aqui and m.foto ~= '' then velha = m.foto end end
    end
    fotografia = arquivo
    g_app.doMapScreenshot('/' .. arquivo)
    enviar('foto', { id = aqui, arquivo = arquivo, level = jogador:getLevel() })
    if velha and velha ~= arquivo and velha:match('^mundo_[%w_]+%.png$') then g_resources.deleteFile('/' .. velha) end
end

local fotos
local function fotografarSempre()
    fotografar()
    fotos = scheduleEvent(fotografarSempre, 30000)
end

local function atualizar(e)
    local antes = estado
    estado = e
    desenharConvidar()
    desenharControle()
    -- Dentro do jogo so a janela Chamar amigos interessa
    if g_game.isOnline() then
        if e.erroId ~= antes.erroId then displayErrorBox('Kaleria HostServer', T(latin(e.erro))) end
        return
    end
    w('status'):setText(T(latin(e.status)))
    -- Atualizacao baixada: o instalador troca os arquivos e abre o jogo de novo
    if e.sair then return g_app.exit() end
    if not pronto then
        pronto = true
        return ir('menu')
    end
    if salvando and not e.ocupado then
        salvando = false
        if e.erroId == antes.erroId then return ir('mundos') end
    end
    if e.ocupado and tela ~= 'espera' then return ir('espera') end
    if e.erroId ~= antes.erroId then
        ir(tela == 'espera' and telaAntes or tela)
        displayErrorBox('Kaleria HostServer', T(latin(e.erro)))
    elseif e.pedeId ~= antes.pedeId then
        visita = e.pede.id
        w('avisoSenha'):setText(e.pede.aviso == 'Senha errada.' and T('Senha errada. Tente de novo:') or ingles and 'Password' or 'Senha')
        w('campoSenha'):setText('')
        ir('senha')
    elseif e.irId ~= antes.irId then
        ir('menu')
        entrarNoJogo(e.ir)
    elseif e.salaId ~= antes.salaId then
        ir('personagens')
    elseif e.abriuId ~= antes.abriuId then
        ir('menu')
        abrirConvidar()
    elseif not e.ocupado and tela == 'espera' then
        ir('menu')
    elseif tela == 'amigos' then
        if json.encode(e.outros) ~= json.encode(antes.outros) then listarAmigos() end
    else
        desenharMenu()
    end
end

function enviar(acao, dados)
    dados = dados or {}
    dados.acao, dados.token = acao, token
    if evento then removeEvent(evento) evento = nil end
    pedido = pedido + 1
    local este = pedido
    HTTP.postJSON('http://127.0.0.1:' .. porta .. '/', dados, function(r, erro)
        if not janela or este ~= pedido then return end
        if erro or type(r) ~= 'table' then
            g_logger.error('HostServer: ' .. tostring(erro))
        else
            atualizar(r)
        end
        if evento then removeEvent(evento) end
        if controle and controle:isVisible() and not estado.ocupado then
            evento = scheduleEvent(function() enviar('controle') end, 150)
            return
        end
        evento = scheduleEvent(function() enviar(tela == 'amigos' and not estado.ocupado and 'procurar' or 'estado') end, estado.celular.preparando and 250 or estado.ocupado and 400 or 2000)
    end)
end

function jogarMundo()
    local linha = w('listaMundos'):getFocusedChild()
    if linha then enviar('mundo', { mundo = linha.dados.nome }) end
end

function visitarMundo()
    local linha = w('listaAmigos'):getFocusedChild()
    if not linha then return end
    visita = linha.dados.id
    enviar('visitar', { id = visita })
end

function jogarPersonagem()
    local linha = w('listaPersonagens'):getFocusedChild()
    if linha then enviar('personagem', { nome = linha.dados.nome, copia = linha.dados.copia, gm = linha.dados.gm }) end
end

function escolherVocacao(v)
    vocacao = v
    for i = 1, 4 do w('voc' .. i):setOn(i == v) end
end

function escolherSexo(s)
    sexo = s
    for i = 0, 1 do w('sexo' .. i):setOn(i == s) end
end

function mostrar()
    if g_game.isOnline() or CharacterList.isVisible() then return end
    janela:show()
    janela:raise()
    janela:focus()
end

-- Espaco ataca o proximo da battle list, na ordem em que ela esta na tela
local function atacarProximo()
    if not g_game.isOnline() then return end
    local lista = g_ui.getRootWidget():recursiveGetChildById('battlePanel')
    if not lista then return end
    local alvos, atual = {}, 0
    for _, linha in ipairs(lista:getChildren()) do
        local c = linha.creature
        -- NPC nao se ataca, e com o modo seguro ligado o servidor recusa atacar jogador
        if c and linha:isVisible() and not c:isNpc() and not (c:isPlayer() and g_game.isSafeFight()) then
            alvos[#alvos + 1] = c
            if linha.isTarget then atual = #alvos end
        end
    end
    local proximo = alvos[atual % math.max(1, #alvos) + 1]
    -- Atacar de novo o mesmo alvo cancelaria o ataque
    if proximo and proximo ~= g_game.getAttackingCreature() then g_game.attack(proximo) end
end

function aoEntrar()
    janela:hide()
    if controle then controle:hide() end
    fotos = scheduleEvent(fotografarSempre, 5000)
    -- Com o chat ligado o espaco e so espaco. Da para trocar a tecla nas opcoes do cliente
    if not espaco then
        espaco = true
        Keybind.new('Movement', 'Attack Next Target', { [CHAT_MODE.ON] = '', [CHAT_MODE.OFF] = 'Space' }, '')
        Keybind.bind('Movement', 'Attack Next Target', { { type = KEY_DOWN, callback = atacarProximo } }, modules.game_interface.getRootPanel())
    end
    -- Enter liga e desliga o chat (desligado = anda no WASD). Liga uma vez so: quem desmarcar nas opcoes fica sem
    if not g_settings.getBoolean('kaleriaEnterChat', false) then
        g_settings.set('kaleriaEnterChat', true)
        modules.client_options.setOption('returnDisablesChat', true)
    end
    -- Controle classico com loot no botao direito de padrao. Tambem uma vez so, e sem mexer em quem ja escolheu outro
    if not g_settings.getBoolean('kaleriaControle', false) then
        g_settings.set('kaleriaControle', true)
        if modules.client_options.getOption('mouseControlMode') == 0 then
            modules.client_options.setOption('lootControlMode', 0, true)
            modules.client_options.setOption('mouseControlMode', 1)
        end
    end
    -- Botao no menu lateral, embaixo do Store. So aparece no mundo aberto neste PC
    local painel = modules.game_mainpanel
    -- Com o menu fechado, os botoes continuavam clicaveis fora do painel, sem aparecer
    painel.optionsController.ui.onPanel:setClipping(true)
    ligarBarras(ingles)
    if not botao and estado.aberto ~= '' then
        botao = painel.addStoreButton('chamarAmigos', T('Chamar amigos para este mundo'), arte('lateral_fechado'), abrirConvidar)
    end
    if botao then
        botao:setVisible(estado.aberto ~= '')
        desenharConvidar()
        painel.reloadMainPanelSizes()
    end
    -- So aparece com um controle ligado no PC
    if not controleBotao then
        controleBotao = painel.addStoreButton('configurarControle', T('Trocar os botões do controle'), arte('lateral_controle'), abrirControle)
        controleBotao:setVisible(false)
        painel.reloadMainPanelSizes()
    end
    desenharControle()
end

function aoSair()
    if controle then controle:hide() end
    aqui = nil
    if fotos then removeEvent(fotos) fotos = nil end
    if convidar then convidar:hide() end
end

function init()
    porta, token = (os.getenv('TL_AGENTE') or ''):match('^(%d+):(%x+)$')
    if not porta then
        -- Abriram o executavel direto: chama o programa principal, que abre o jogo do jeito certo
        local raiz = g_resources.getWorkDir() .. '../'
        g_platform.spawnProcess(raiz .. 'runtime/python/pythonw.exe', { '-I', '-X', 'utf8', raiz .. 'kaleria.py' })
        scheduleEvent(function() g_app.exit() end, 500)
        return
    end

    ingles = modules.client_locales.getCurrentLocale().name ~= 'pt'
    janela = g_ui.displayUI(ingles and 'hostserver_en' or 'hostserver')
    janela:hide()
    -- Cantos da tela inicial: cafe pro dev e idioma
    cafe = g_ui.createWidget('HSCanto', g_ui.getRootWidget())
    cafe:setText('Donate a coffee for this older dev')
    cafe:setWidth(300)
    cafe:addAnchor(AnchorLeft, 'parent', AnchorLeft)
    cafe:setMarginLeft(10)
    cafe.onClick = function()
        w('cafe4'):setText('')
        ir('cafe')
    end
    idioma = g_ui.createWidget('HSCanto', g_ui.getRootWidget())
    idioma:setText('Language')
    idioma:setWidth(100)
    idioma:addAnchor(AnchorRight, 'parent', AnchorRight)
    idioma:setMarginRight(10)
    idioma.onClick = function()
        modules.client_locales.createWindow()
        -- A fonte original deste titulo sai embaralhada
        modules.client_locales.localesWindow:getFirstChild():setFont('hostserver-grande')
    end
    controleCanto = g_ui.createWidget('HSCanto', g_ui.getRootWidget())
    controleCanto:setText(T('Controle'))
    controleCanto:setWidth(100)
    controleCanto:addAnchor(AnchorRight, 'parent', AnchorRight)
    controleCanto:setMarginRight(120)
    controleCanto.onClick = abrirControle
    janela.onVisibilityChange = cantos
    w('doarFora'):setVisible(DOAR_FORA ~= '')
    w('doarFora').onClick = function() g_platform.openUrl(DOAR_FORA) end
    w('voltar8').onClick = function() ir('menu') end
    w('copiarPix').onClick = function()
        g_window.setClipboardText(PIX)
        w('cafe4'):setText(T('Código copiado!'))
    end
    w('meusmundos').onClick = function() ir('mundos') end
    w('amigos').onClick = function() ir('amigos') enviar('procurar') end
    w('comcodigo').onClick = function() ir('codigo') end
    w('entrarAmigo').onClick = visitarMundo
    w('entrarSenha').onClick = function() enviar('visitar', { id = visita, chave = w('campoSenha'):getText() }) end
    w('sair').onClick = function() g_app.exit() end
    w('atualizar').onClick = function() enviar('atualizar') end
    w('voltarmundo').onClick = function() enviar('mundo', { mundo = estado.aberto }) end
    w('convidar').onClick = abrirConvidar
    w('fecharmundo').onClick = function() enviar('fechar') end
    w('novoMundo').onClick = function()
        abrirRegras()
        ir('novomundo')
    end
    w('verRegras').onClick = function()
        local linha = w('listaMundos'):getFocusedChild()
        if not linha then return end
        abrirRegras(linha.dados)
        ir('novomundo')
    end
    w('salvarRegras').onClick = function()
        salvando = true
        enviar('regras', { mundo = w('nomeMundo'):getText(), regras = lerRegras() })
    end
    for _, nome in ipairs(INFINITOS) do w('infinito_' .. nome).onClick = function(b) b:setOn(not b:isOn()) end end
    for nome, maximo in pairs(REGRAS) do
        local campo = w('regra_' .. nome)
        campo:setValidCharacters('0123456789')
        campo.onTextChange = function(c, texto)
            if (tonumber(texto) or 0) > maximo then c:setText(tostring(maximo)) end
        end
    end
    w('jogarMundo').onClick = jogarMundo
    w('soAbrir').onClick = function()
        local linha = w('listaMundos'):getFocusedChild()
        if linha then enviar('mundo', { mundo = linha.dados.nome, so_abrir = true }) end
    end
    w('criarMundo').onClick = function() enviar('mundo', { mundo = w('nomeMundo'):getText(), criar = true, regras = lerRegras() }) end
    w('colar').onClick = function() w('campoCodigo'):setText(g_window.getClipboardText()) end
    w('entrarCodigo').onClick = function() enviar('codigo', { codigo = w('campoCodigo'):getText() }) end
    w('novoPersonagem').onClick = function() ir('novopersonagem') end
    w('jogarPersonagem').onClick = jogarPersonagem
    w('criarPersonagem').onClick = function() enviar('novo', { nome = w('nomePersonagem'):getText(), voc = vocacao, sexo = sexo }) end
    for i = 1, 6 do w('voltar' .. i).onClick = function() ir('menu') end end
    for _, i in ipairs({ 3, 7 }) do w('voltar' .. i).onClick = function() ir('amigos') end end
    for i = 1, 4 do w('voc' .. i).onClick = function() escolherVocacao(i) end end
    escolherVocacao(4)
    for i = 0, 1 do w('sexo' .. i).onClick = function() escolherSexo(i) end end
    escolherSexo(1)
    ir('menu')
    modules.client_background.hideVersionLabel()
    for _, id in ipairs({ 'topLeftOnlinePlayers', 'topLeftDiscord', 'topLeftYoutube' }) do
        local enfeite = g_ui.getRootWidget():recursiveGetChildById(id)
        if enfeite then enfeite:hide() end
    end

    -- Toda vez que o cliente mostraria a tela de login padrao, mostra a nossa
    mostrarOriginal = EnterGame.show
    EnterGame.show = mostrar
    -- Ao sair do jogo o cliente abriria a lista de personagens padrao; volta para a nossa tela
    listaOriginal = CharacterList.show
    CharacterList.show = function()
        if entrando then return listaOriginal() end
        mostrar()
    end
    -- Ultima foto antes de sair do mundo
    sairOriginal = g_game.safeLogout
    g_game.safeLogout = function(...)
        pcall(fotografar)
        return sairOriginal(...)
    end
    connect(g_game, { onGameStart = aoEntrar, onGameEnd = aoSair })
    enviar('estado')

    -- Trocar o idioma recarrega os modulos com o jogo aberto, e o cliente mostraria o login padrao
    if g_app.isRunning() and not g_game.isOnline() then
        scheduleEvent(function()
            if not janela or g_game.isOnline() then return end
            EnterGame.hide()
            mostrar()
        end, 200)
    end
end

function terminate()
    if evento then removeEvent(evento) evento = nil end
    if not janela then return end
    disconnect(g_game, { onGameStart = aoEntrar, onGameEnd = aoSair })
    if espaco then Keybind.delete('Movement', 'Attack Next Target') end
    EnterGame.show, CharacterList.show, g_game.safeLogout = mostrarOriginal, listaOriginal, sairOriginal
    if fotos then removeEvent(fotos) fotos = nil end
    if botao then botao:destroy() botao = nil end
    if convidar then convidar:destroy() convidar = nil end
    if cafe then cafe:destroy() cafe = nil end
    if idioma then idioma:destroy() idioma = nil end
    if controleCanto then controleCanto:destroy() controleCanto = nil end
    if controleBotao then controleBotao:destroy() controleBotao = nil end
    if controle then controle:destroy() controle = nil end
    janela.onVisibilityChange = nil
    janela:destroy()
    janela = nil
end
