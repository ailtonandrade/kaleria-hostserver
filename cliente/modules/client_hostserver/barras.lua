-- Abas no canto do mapa para esconder os atalhos, os tempos das magias e o chat. O mapa ocupa o espaco que sobra.
-- Vale no jogo do PC e no navegador do PC; o celular tem a tela dele.
local CHAT_MINIMO = 62
local abas, mostra, alturaChat, chatDePassagem, agendado

local function jogo() return modules.game_interface end
local function raiz() return jogo().getRootPanel() end
local function peca(id) return raiz():getChildById(id) end
-- Os tempos das magias ficam dentro do painel do chat, em cima dele, e o cliente ja tem uma opcao para eles
local function verEsperas() return modules.client_options.getOption('showSpellGroupCooldowns') end
-- O isChatEnabled do cliente olha se a caixa de texto esta na tela, e escondida ela nunca esta
local function escrevendo() return not modules.game_console.consoleToggleChat.isChecked end
local function verChat() return mostra.chat or chatDePassagem end

-- Altura de tudo que fica entre o mapa e o chat
local function altura()
    local a = peca('gameBottomStatsBarPanel'):getHeight()
    if mostra.atalhos then a = a + peca('gameBottomActionPanel'):getHeight() end
    if verEsperas() then a = a + 30 end
    return a
end

local function margem(chat)
    local maximo = raiz():getHeight() - 150
    return math.max(0, math.min(altura() + (verChat() and math.max(CHAT_MINIMO, chat) or 0), maximo))
end

local function guardar()
    g_settings.setNode('kaleriaBarras', { atalhos = mostra.atalhos, chat = mostra.chat, altura = alturaChat })
    g_settings.save()
end

local function aplicar()
    agendado = nil
    if not abas or not g_game.isOnline() then return end
    -- No modo de tela cheia do cliente o mapa passa por baixo de tudo: ali nada muda
    local cheia = peca('gameMapPanel'):isOn()
    abas:setVisible(not cheia)
    if cheia then return end
    local atalhos, chat = peca('gameBottomActionPanel'), jogo().getBottomPanel()
    atalhos:setVisible(mostra.atalhos)
    peca('lockPanel'):setVisible(mostra.atalhos)
    modules.game_cooldown.cooldownWindow:setHeight(verEsperas() and 30 or 2)
    modules.game_console.consolePanel:setVisible(verChat())
    chat:setVisible(verChat() or verEsperas())
    chat:addAnchor(AnchorTop, mostra.atalhos and 'gameBottomActionPanel' or 'gameBottomStatsBarPanel', AnchorBottom)
    jogo().getBottomSplitter():setMarginBottom(margem(alturaChat))
    for _, aba in ipairs(abas:getChildren()) do
        local ligada = mostra[aba:getId()]
        if aba:getId() == 'esperas' then ligada = verEsperas() end
        aba:setColor(ligada and '#f0c469' or '#8f99b3')
    end
end

local function depois()
    if not agendado then agendado = scheduleEvent(aplicar, 20) end
end

local function alternar(qual)
    if qual == 'esperas' then
        modules.client_options.setOption('showSpellGroupCooldowns', not verEsperas())
        return aplicar()
    end
    mostra[qual] = not mostra[qual]
    if qual == 'chat' then
        chatDePassagem = false
        -- Chat escondido nao pode continuar pegando o que a pessoa digita
        if not mostra.chat and escrevendo() then modules.game_console.toggleChat() end
    end
    guardar()
    aplicar()
end

local function criar(nomes)
    abas = g_ui.createWidget('UIWidget', raiz())
    abas:setId('kaleriaAbas')
    abas:setPhantom(true)
    abas:setFocusable(false)
    abas:addAnchor(AnchorRight, 'gameMapPanel', AnchorRight)
    abas:addAnchor(AnchorBottom, 'gameMapPanel', AnchorBottom)
    local x = 0
    for _, n in ipairs(nomes) do
        local aba = g_ui.createWidget('UIWidget', abas)
        aba:setId(n[1])
        aba:setFocusable(false)
        aba:setFont('verdana-11px-antialised')
        aba:setText(n[2])
        aba:setTooltip(n[3])
        aba:setSize({ width = 62, height = 18 })
        aba:setBackgroundColor('#141925')
        aba:setBorderWidth(1)
        aba:setBorderColor('#4a5470')
        aba:setOpacity(.65)
        aba:addAnchor(AnchorLeft, 'parent', AnchorLeft)
        aba:addAnchor(AnchorTop, 'parent', AnchorTop)
        aba:setMarginLeft(x)
        aba.onHoverChange = function(a, em) a:setOpacity(em and 1 or .65) end
        aba.onClick = function() alternar(n[1]) end
        x = x + 64
    end
    abas:setSize({ width = x - 2, height = 18 })

    local divisor = jogo().getBottomSplitter()
    divisor.canUpdateMargin = function(_, nova)
        if not verChat() then return margem(0) end
        alturaChat = math.max(CHAT_MINIMO, nova - altura())
        guardar()
        return margem(alturaChat)
    end
    divisor.onGeometryChange = depois
    connect(peca('gameBottomActionPanel'), { onGeometryChange = depois })

    -- Enter com o chat escondido: ele aparece para escrever e some de novo depois
    local original = modules.game_console.toggleChat
    local mudou = 0
    modules.game_console.toggleChat = function(...)
        mudou = g_clock.millis()
        original(...)
        chatDePassagem = not mostra.chat and escrevendo()
        aplicar()
    end
    -- Escondido, o painel do chat nao escuta o teclado. O tempo evita responder de novo ao Enter que acabou de fecha-lo
    g_keyboard.bindKeyDown('Enter', function()
        if not verChat() and g_clock.millis() - mudou > 100 then modules.game_console.switchChatOnCall() end
    end, raiz())
end

-- Ao entrar, o cliente cria o Quest Tracker ja aberto e esquece onde ele estava. Devolve o que a pessoa deixou
local function quemEra()
    local todas = g_settings.getNode('CharMiniWindows')
    local minhas = todas and todas[g_game.getCharacterName()]
    return minhas and minhas.QuestLogTracker
end

local function arrumarTracker(era, vezes)
    if not g_game.isOnline() then return end
    local janela
    -- O botao do menu tem o mesmo nome; a janela e a que fica em uma das colunas
    for _, coluna in ipairs(raiz():getChildren()) do
        local f = coluna:getChildById('QuestLogTracker')
        if f and f.setupOnStart then janela = f end
    end
    if not janela then
        -- Ele so nasce quando o servidor manda a lista de missoes
        if vezes > 0 then scheduleEvent(function() arrumarTracker(era, vezes - 1) end, 250) end
        return
    end
    if not janela.save then
        janela.save = true
        -- O botao do menu so esconde a janela, sem anotar que ela foi fechada
        connect(janela, { onVisibilityChange = function(j)
            if g_game.isOnline() and j:getParent() then j:setSettings({ closed = not j:isExplicitlyVisible() }) end
        end })
    end
    if not era or era.closed == true or era.closed == 'true' then return janela:close() end
    janela:setSettings(era)
    janela:setupOnStart()
end

function ligarBarras(ingles)
    local tracker = quemEra()
    if not abas then
        local g = g_settings.getNode('kaleriaBarras') or {}
        local function sim(v) return v == nil or v == true or v == 'true' end
        mostra = { atalhos = sim(g.atalhos), chat = sim(g.chat) }
        alturaChat = tonumber(g.altura)
        -- O loot no meio da tela tapava o jogo. Desliga uma vez so: continua no chat, e da para religar nas opcoes
        if not g_settings.getBoolean('kaleriaLootTela', false) then
            g_settings.set('kaleriaLootTela', true)
            modules.client_options.setOption('showLootMessagesOnScreen', false)
        end
        criar(ingles and {
            { 'atalhos', 'Hotkeys', 'Show or hide the hotkey bar' }, { 'esperas', 'Spells', 'Show or hide the spell cooldowns' }, { 'chat', 'Chat', 'Show or hide the chat. Enter opens it to type' }
        } or {
            { 'atalhos', 'Atalhos', 'Mostrar ou esconder a barra de atalhos' }, { 'esperas', 'Magias', 'Mostrar ou esconder os tempos das magias' }, { 'chat', 'Chat', 'Mostrar ou esconder o chat. Enter abre para escrever' }
        })
    end
    -- Espera o cliente terminar de montar as barras dele
    scheduleEvent(function()
        if not g_game.isOnline() then return end
        -- O cavebot vem com o cliente, mas desligado. So no PC: no celular ele tomaria o lugar das nossas mensagens
        g_modules.ensureModuleLoaded('game_bot')
        -- A janela dele abriria sozinha na primeira vez: fica so o botao no menu
        if not g_settings.getBoolean('kaleriaBot', false) then
            g_settings.set('kaleriaBot', true)
            modules.game_bot.botWindow:close()
        end
        if not alturaChat then alturaChat = math.max(CHAT_MINIMO, jogo().getBottomSplitter():getMarginBottom() - altura()) end
        if not mostra.chat and escrevendo() then modules.game_console.toggleChat() end
        arrumarTracker(tracker, 40)
        aplicar()
    end, 400)
end
