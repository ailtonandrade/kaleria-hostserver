-- Tela inicial do Kaleria HostServer. Uma decisao por tela, como no Minecraft.
-- Conversa com o programa escondido (kaleria.py), que liga o servidor e copia personagens.
local janela, botao, convidar, porta, token, evento, mostrarOriginal, sairOriginal, listaOriginal, entrando, fotografia, visita, aqui
local tela, telaAntes, vocacao, pedido = 'menu', 'menu', 4, 0
local estado, pronto = { ocupado = false, aberto = '', mundos = {}, outros = {} }, false

local VOCACOES = { 'Mago', 'Druida', 'Paladino', 'Cavaleiro', 'Mago', 'Druida', 'Paladino', 'Cavaleiro' }
local TELAS = { 'mundos', 'amigos', 'senha', 'novomundo', 'codigo', 'personagens', 'novopersonagem', 'espera' }

local function w(id) return janela:recursiveGetChildById(id) end

-- O programa responde em UTF-8 e as fontes do cliente usam Latin-1
local function latin(t)
    return (tostring(t or ''):gsub('\194([\128-\191])', '%1'):gsub('\195([\128-\191])', function(c) return string.char(c:byte() + 64) end))
end

local function desenharMenu()
    local aberto = estado.aberto ~= ''
    for _, id in ipairs({ 'meusmundos', 'amigos', 'sair' }) do w(id):setVisible(tela == 'menu' and not aberto) end
    for _, id in ipairs({ 'voltarmundo', 'convidar', 'fecharmundo' }) do w(id):setVisible(tela == 'menu' and aberto) end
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

local ESTADOS = { aberto = { 'Aberto', '#8fdc7a' }, senha = { 'Com senha', '#e8bc62' }, cheio = { 'Cheio', '#e07a6a' }, fechado = { 'Fechado', '#7d879c' }, meu = { '', '#ffffff' } }

local function dia(quando)
    if quando == 0 then return '' end
    local d = os.date('%d/%m', quando)
    return d == os.date('%d/%m') and 'hoje' or d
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
        linha:getChildById('detalhe'):setText(m.personagem ~= '' and latin(m.personagem) .. ', level ' .. m.level or 'Você ainda não jogou aqui')
        local e = ESTADOS[m.estado]
        linha:getChildById('estado'):setText(e[1])
        linha:getChildById('estado'):setColor(e[2])
        linha:getChildById('extra'):setText(m.jogadores >= 0 and m.jogadores .. (m.maximo > 0 and '/' .. m.maximo or '') .. ' jogando' or dia(m.quando))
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
    w('amigosVazio'):setText(#estado.outros == 0 and 'Nenhum mundo aberto na sua rede.' or '')
    w('entrarAmigo'):setEnabled(#estado.outros > 0)
end

function ir(para)
    if para == 'mundos' then
        if #estado.mundos == 0 then para = 'novomundo' end
        listarMundos('listaMundos', estado.mundos, jogarMundo)
    elseif para == 'amigos' then
        listarAmigos()
    elseif para == 'personagens' then
        local itens = {}
        for _, p in ipairs(estado.sala.personagens) do
            local d = (VOCACOES[p.voc] or '') .. ', level ' .. p.level
            if p.de ~= '' then d = d .. '  (copiar de ' .. p.de .. ')' end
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
    if para == 'novomundo' and w('nomeMundo'):getText() == '' then w('nomeMundo'):setText('Meu Mundo') end
end

local function entrarNoJogo(r)
    local login = g_ui.getRootWidget():recursiveGetChildById('enterGame')
    login:getChildById('accountNameTextEdit'):setText(r.login)
    login:getChildById('accountPasswordTextEdit'):setText(r.senha)
    login:getChildById('serverHostTextEdit'):setText('http://' .. r.ip .. '/login.php')
    login:getChildById('serverPortTextEdit'):setText('8088')
    login:getChildById('httpLoginBox'):setChecked(true)
    aqui = r.id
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
local function desenharConvidar()
    if botao then botao:setImageSource('/images/hostserver/lateral_' .. (estado.publico and 'aberto' or 'fechado')) end
    if not convidar or not convidar:isVisible() then return end
    local function c(id) return convidar:getChildById(id) end
    local aberto = estado.publico
    c('frase'):setText(aberto and 'Pronto! Seu amigo abre o jogo, clica em\nJogar com amigos e escolhe ' .. estado.aberto .. '.'
        or 'Seus amigos vão ver o mundo na lista deles,\nna mesma rede que você.')
    c('rotulo'):setText(aberto and 'Se não aparecer na lista, mande o código:' or 'Senha (se quiser)')
    c('codigo'):setText(estado.codigo)
    for _, id in ipairs({ 'codigo', 'parar', 'copiar' }) do c(id):setVisible(aberto) end
    for _, id in ipairs({ 'senha', 'abrir', 'maximo', 'rotuloMaximo', 'dica' }) do c(id):setVisible(not aberto) end
    c('liberar'):setVisible(aberto and not estado.rede)
end

function abrirConvidar()
    if not convidar then
        convidar = g_ui.createWidget('HSConvidar', g_ui.getRootWidget())
        local function c(id) return convidar:getChildById(id) end
        c('fechar').onClick = function() convidar:hide() end
        c('parar').onClick = function() enviar('parar') end
        c('abrir').onClick = function() enviar('chamar', { chave = c('senha'):getText(), maximo = c('maximo'):getText() }) end
        c('liberar').onClick = function() enviar('liberar') end
        c('copiar').onClick = function()
            g_window.setClipboardText(estado.codigo)
            c('rotulo'):setText('Código copiado!')
        end
        c('maximo'):setValidCharacters('0123456789')
        convidar.onEscape = function() convidar:hide() end
    end
    convidar:getChildById('senha'):setText(latin(estado.senhaMundo))
    convidar:getChildById('maximo'):setText(estado.maximo > 0 and tostring(estado.maximo) or '')
    convidar:show()
    convidar:raise()
    convidar:focus()
    if not estado.publico then convidar:getChildById('senha'):focus() end
    desenharConvidar()
    enviar('ver_rede')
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
    -- Dentro do jogo so a janela Chamar amigos interessa
    if g_game.isOnline() then
        if e.erroId ~= antes.erroId then displayErrorBox('Kaleria HostServer', latin(e.erro)) end
        return
    end
    w('status'):setText(latin(e.status))
    if not pronto then
        pronto = true
        return ir('menu')
    end
    if e.ocupado and tela ~= 'espera' then return ir('espera') end
    if e.erroId ~= antes.erroId then
        ir(tela == 'espera' and telaAntes or tela)
        displayErrorBox('Kaleria HostServer', latin(e.erro))
    elseif e.pedeId ~= antes.pedeId then
        visita = e.pede.id
        w('avisoSenha'):setText(e.pede.aviso == 'Senha errada.' and 'Senha errada. Tente de novo:' or 'Senha')
        w('campoSenha'):setText('')
        ir('senha')
    elseif e.irId ~= antes.irId then
        ir('menu')
        entrarNoJogo(e.ir)
    elseif e.salaId ~= antes.salaId then
        ir('personagens')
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
        evento = scheduleEvent(function() enviar(tela == 'amigos' and not estado.ocupado and 'procurar' or 'estado') end, estado.ocupado and 400 or 2000)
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
    if linha then enviar('personagem', { nome = linha.dados.nome, copia = linha.dados.copia }) end
end

function escolherVocacao(v)
    vocacao = v
    for i = 1, 4 do w('voc' .. i):setOn(i == v) end
end

function mostrar()
    if g_game.isOnline() or CharacterList.isVisible() then return end
    janela:show()
    janela:raise()
    janela:focus()
end

function aoEntrar()
    janela:hide()
    fotos = scheduleEvent(fotografarSempre, 5000)
    -- Botao no menu lateral, embaixo do Store. So aparece no mundo aberto neste PC
    local painel = modules.game_mainpanel
    if not botao and estado.aberto ~= '' then
        botao = painel.addStoreButton('chamarAmigos', 'Chamar amigos para este mundo', '/images/hostserver/lateral_fechado', abrirConvidar)
    end
    if botao then
        botao:setVisible(estado.aberto ~= '')
        desenharConvidar()
        painel.reloadMainPanelSizes()
    end
end

function aoSair()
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

    janela = g_ui.displayUI('hostserver')
    janela:hide()
    w('meusmundos').onClick = function() ir('mundos') end
    w('amigos').onClick = function() ir('amigos') enviar('procurar') end
    w('comcodigo').onClick = function() ir('codigo') end
    w('entrarAmigo').onClick = visitarMundo
    w('entrarSenha').onClick = function() enviar('visitar', { id = visita, chave = w('campoSenha'):getText() }) end
    w('sair').onClick = function() g_app.exit() end
    w('voltarmundo').onClick = function() enviar('mundo', { mundo = estado.aberto }) end
    w('convidar').onClick = abrirConvidar
    w('fecharmundo').onClick = function() enviar('fechar') end
    w('novoMundo').onClick = function() ir('novomundo') end
    w('jogarMundo').onClick = jogarMundo
    w('criarMundo').onClick = function() enviar('mundo', { mundo = w('nomeMundo'):getText(), criar = true }) end
    w('colar').onClick = function() w('campoCodigo'):setText(g_window.getClipboardText()) end
    w('entrarCodigo').onClick = function() enviar('codigo', { codigo = w('campoCodigo'):getText() }) end
    w('novoPersonagem').onClick = function() ir('novopersonagem') end
    w('jogarPersonagem').onClick = jogarPersonagem
    w('criarPersonagem').onClick = function() enviar('novo', { nome = w('nomePersonagem'):getText(), voc = vocacao }) end
    for i = 1, 6 do w('voltar' .. i).onClick = function() ir('menu') end end
    for _, i in ipairs({ 3, 7 }) do w('voltar' .. i).onClick = function() ir('amigos') end end
    for i = 1, 4 do w('voc' .. i).onClick = function() escolherVocacao(i) end end
    escolherVocacao(4)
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
    EnterGame.show, CharacterList.show, g_game.safeLogout = mostrarOriginal, listaOriginal, sairOriginal
    if fotos then removeEvent(fotos) fotos = nil end
    if botao then botao:destroy() botao = nil end
    if convidar then convidar:destroy() convidar = nil end
    janela:destroy()
    janela = nil
end
