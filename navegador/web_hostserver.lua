-- Entrada pelo navegador: a pagina ja escolheu o personagem, aqui so entra no mundo.
local entrando, mostrarOriginal, listaOriginal, espaco

local function atacarProximo()
    if not g_game.isOnline() then return end
    local lista = g_ui.getRootWidget():recursiveGetChildById('battlePanel')
    if not lista then return end
    local alvos, atual = {}, 0
    for _, linha in ipairs(lista:getChildren()) do
        local c = linha.creature
        if c and linha:isVisible() and not c:isNpc() and not (c:isPlayer() and g_game.isSafeFight()) then
            alvos[#alvos + 1] = c
            if linha.isTarget then atual = #alvos end
        end
    end
    local proximo = alvos[atual % math.max(1, #alvos) + 1]
    if proximo and proximo ~= g_game.getAttackingCreature() then g_game.attack(proximo) end
end

local function entrar()
    local s = KALERIA_WEB
    local login = g_ui.getRootWidget():recursiveGetChildById('enterGame')
    login:getChildById('accountNameTextEdit'):setText(s.login)
    login:getChildById('accountPasswordTextEdit'):setText(s.senha)
    login:getChildById('serverHostTextEdit'):setText(s.esquema .. '://' .. s.host .. '/login.php')
    login:getChildById('serverPortTextEdit'):setText(s.porta)
    login:getChildById('httpLoginBox'):setChecked(s.esquema == 'http')
    entrando = true
    EnterGame.doLogin()
    local tentativas = 0
    local function escolher()
        tentativas = tentativas + 1
        if g_game.isOnline() or tentativas > 150 then return end
        if not CharacterList.isVisible() then return scheduleEvent(escolher, 200) end
        local lista = g_ui.getRootWidget():recursiveGetChildById('charactersWindow'):getChildById('characters')
        for _, linha in ipairs(lista:getChildren()) do
            if linha.characterName == s.nome then
                lista:focusChild(linha, KeyboardFocusReason)
                entrando = false
                return CharacterList.doLogin()
            end
        end
    end
    scheduleEvent(escolher, 200)
end

function aoEntrar()
    print('KALERIA dentro do mundo')
    -- Com o menu fechado, os botoes continuavam clicaveis fora do painel, sem aparecer
    modules.game_mainpanel.optionsController.ui.onPanel:setClipping(true)
    if not espaco then
        espaco = true
        Keybind.new('Movement', 'Attack Next Target', { [CHAT_MODE.ON] = '', [CHAT_MODE.OFF] = 'Space' }, '')
        Keybind.bind('Movement', 'Attack Next Target', { { type = KEY_DOWN, callback = atacarProximo } }, modules.game_interface.getRootPanel())
    end
    if not g_settings.getBoolean('kaleriaEnterChat', false) then
        g_settings.set('kaleriaEnterChat', true)
        modules.client_options.setOption('returnDisablesChat', true)
    end
    if not g_settings.getBoolean('kaleriaControle', false) then
        g_settings.set('kaleriaControle', true)
        modules.client_options.setOption('lootControlMode', 0, true)
        modules.client_options.setOption('mouseControlMode', 1)
    end
    if KALERIA_WEB.celular == '1' then ligarHud() end
end

function init()
    mostrarOriginal, listaOriginal = EnterGame.show, CharacterList.show
    EnterGame.show = function() EnterGame.hide() end
    CharacterList.show = function() if entrando then return listaOriginal() end end
    connect(g_game, { onGameStart = aoEntrar, onGameEnd = desligarHud })
    scheduleEvent(function() EnterGame.hide() entrar() end, 500)
end

function terminate()
    disconnect(g_game, { onGameStart = aoEntrar, onGameEnd = desligarHud })
    EnterGame.show, CharacterList.show = mostrarOriginal, listaOriginal
end
