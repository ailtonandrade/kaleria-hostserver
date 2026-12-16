-- HUD de celular: a tela bonita e HTML (hud.js). Aqui fica a conversa dela com o jogo.
-- Jogo -> HTML: linhas "KUI:tipo json" na saida padrao. HTML -> jogo: arquivos /k/1, /k/2... em ordem.
local mapa, ciclo, cicloDados, direcao, usarCom, talkAntes, textoAntes
local proximo, ultimo, acoes, base = 1, {}, {}, {}

local function utf8(t)
    return (tostring(t or ''):gsub('[\128-\255]', function(c)
        local b = c:byte()
        return b < 192 and '\194' .. c or '\195' .. string.char(b - 64)
    end))
end

local function latin(t)
    return (t:gsub('\194([\128-\191])', '%1'):gsub('\195([\128-\191])', function(c) return string.char(c:byte() + 64) end))
end

local function mandar(tipo, dados)
    io.stdout:write('KUI:' .. tipo .. ' ' .. json.encode(dados) .. '\n')
    io.stdout:flush()
end

-- So manda o que mudou
local function seMudou(tipo, dados)
    local t = json.encode(dados)
    if ultimo[tipo] == t then return end
    ultimo[tipo] = t
    mandar(tipo, dados)
end

local function eu() return g_game.getLocalPlayer() end
local function distancia(a, b) return a.z == b.z and math.max(math.abs(a.x - b.x), math.abs(a.y - b.y)) or 99 end

-- ------------------------------------------------------------ estado

local function verItem(i)
    if not i then return false end
    return { i:getId(), math.max(1, i:isStackable() and i:getCount() or 1), i:isContainer() and 1 or 0, i:isMultiUse() and 1 or 0, (g_things.getThingType(i:getId(), ThingCategoryItem):isCloth() or i:isAmmo()) and 1 or 0 }
end

local function monstros()
    local p, lista = eu(), {}
    if not p then return lista end
    local pos = p:getPosition()
    for _, c in ipairs(g_map.getSpectators(pos, false)) do
        if c ~= p and not c:isDead() and c:canBeSeen() then
            local d = distancia(pos, c:getPosition())
            if d <= 9 then lista[#lista + 1] = { c = c, d = d } end
        end
    end
    table.sort(lista, function(a, b) return a.d == b.d and a.c:getId() < b.c:getId() or a.d < b.d end)
    return lista
end

local magias, nivelMagias, entrouAgora
local function atualizar()
    local p = eu()
    if not p or not g_game.isOnline() then return end
    seMudou('vida', { hp = p:getHealth(), hpm = p:getMaxHealth(), mp = p:getMana(), mpm = p:getMaxMana(), lv = p:getLevel(),
        xp = p:getLevelPercent(), cap = math.floor(p:getFreeCapacity()), voc = p:getVocation(), soul = p:getSoul(), nome = utf8(p:getName()),
        estados = p:getStates() })
    -- Subiu de nivel ou mudou de vocacao: pode ter magia nova
    local chave = p:getLevel() .. ':' .. p:getVocation()
    if nivelMagias ~= chave then
        nivelMagias = chave
        magias()
    end
    local equip = {}
    for s = 1, 10 do equip[s] = verItem(p:getInventoryItem(s)) end
    seMudou('equip', equip)

    local malas = {}
    for id, c in pairs(g_game.getContainers()) do
        local itens = {}
        for _, i in ipairs(c:getItems()) do itens[#itens + 1] = verItem(i) end
        malas[#malas + 1] = { id = id, nome = utf8(c:getName()), cap = c:getCapacity(), pai = c:hasParent(), icone = c:getContainerItem():getId(), itens = itens,
            pagina = c:hasPages() and { c:getFirstIndex(), c:getSize() } or false }
    end
    table.sort(malas, function(a, b) return a.id < b.id end)
    seMudou('malas', malas)

    local alvo, lista = g_game.getAttackingCreature(), {}
    for i, m in ipairs(monstros()) do
        if i > 20 then break end
        local c = m.c
        lista[i] = { id = c:getId(), nome = utf8(c:getName()), hp = c:getHealthPercent(), t = c:isNpc() and 'n' or c:isPlayer() and 'p' or 'm' }
    end
    seMudou('perto', lista)
    seMudou('alvo', { id = alvo and alvo:getId() or 0, nome = alvo and utf8(alvo:getName()) or '', hp = alvo and alvo:getHealthPercent() or 0 })
    local sk = { { 'Magia', p:getMagicLevel(), p:getMagicLevelPercent() } }
    for i, nome in ipairs({ 'Punho', 'Clava', 'Espada', 'Machado', 'Distância', 'Escudo', 'Pesca' }) do
        sk[#sk + 1] = { nome, p:getSkillLevel(i - 1), p:getSkillLevelPercent(i - 1) }
    end
    local st = p:getStamina()
    seMudou('skills', { lista = sk, xp = p:getExperience(), stamina = st, vel = p:getSpeed() })
    seMudou('modo', { luta = g_game.getFightMode(), seguir = g_game.getChaseMode(), seguro = g_game.isSafeFight() })

    -- Janela propria do cliente aberta (loja do NPC, roupa...): o HTML sai da frente
    local aberta = { 0, 0 }
    for _, f in ipairs(g_ui.getRootWidget():getChildren()) do
        if f:isVisible() and not base[f:getId()] and not f:isPhantom() and f:getWidth() > 60 and f:getHeight() > 30 then
            aberta = { math.max(aberta[1], f:getWidth()), math.max(aberta[2], f:getHeight()) }
        end
    end
    -- O cliente pode estar ampliando o proprio desenho: manda em pontos de tela
    local k = g_window.getWidth() / g_ui.getRootWidget():getWidth()
    seMudou('janela', { math.ceil(aberta[1] * k), math.ceil(aberta[2] * k) })
end

-- O desenho original do cliente fica escondido; sobra so o mapa, na tela inteira
local function limpar()
    local raiz = modules.game_interface.getRootPanel()
    for _, f in ipairs(raiz:getChildren()) do
        if f ~= mapa and f:isVisible() then f:hide() end
    end
    for _, f in ipairs(mapa:getChildren()) do
        if f:isVisible() then f:hide() end
    end
    for _, f in pairs(base) do
        if f ~= raiz and not f:isDestroyed() and f:isVisible() then f:hide() end
    end
end

local function ajustarMapa()
    local deitado = g_window.getWidth() > g_window.getHeight()
    for _, f in ipairs({ modules.game_interface.getRootPanel(), mapa }) do
        f:breakAnchors()
        f:setMargin(0)
        f:fill('parent')
    end
    mapa:setKeepAspectRatio(false)
    mapa:setLimitVisibleRange(false)
    -- O tamanho novo so vale no proximo quadro; antes disso o zoom sairia errado
    scheduleEvent(function()
        if not ciclo then return end
        mapa:setZoom(deitado and 8 or 15)
        local v = mapa:getVisibleDimension()
        -- O servidor so manda 6 quadrados acima do jogador; numa tela comprida sobra uma faixa vazia no topo
        local l, a = mapa:getWidth(), mapa:getHeight()
        mandar('faixa', math.max(0, (a / 2 - 6.5 * math.max(l / v.width, a / v.height)) / a))
    end, 100)
end

function magias()
    local lista, p = {}, eu()
    local voc = translateVocation(p:getVocation())
    for _, perfil in pairs(SpellInfo) do
        for _, m in pairs(perfil) do
            if m.type == 'Instant' and not m.parameter and table.contains(m.vocations, voc) and m.level <= p:getLevel() then
                local grupos = {}
                for g in pairs(m.group) do grupos[#grupos + 1] = g end
                lista[#lista + 1] = { n = utf8(m.name), f = utf8(m.words), i = m.clientId, id = m.id, lv = m.level, mp = m.mana, g = grupos }
            end
        end
    end
    table.sort(lista, function(a, b) return a.lv == b.lv and a.n < b.n or a.lv < b.lv end)
    mandar('magias', lista)
end

-- ------------------------------------------------------------ acoes

local function aviso(t) mandar('aviso', t) end

local function usarEm(item, criatura, tile)
    if criatura then return g_game.useWith(item, criatura) end
    local alvo = tile and (tile:getTopMultiUseThing() or tile:getGround())
    if alvo then g_game.useWith(item, alvo) end
end

local function abrir(coisa)
    if coisa:getParentContainer() then g_game.open(coisa, coisa:getParentContainer()) else g_game.open(coisa) end
end

-- O cliente pode ampliar o proprio desenho; o toque vem em pontos de tela
local function ampliado() return g_window.getWidth() / g_ui.getRootWidget():getWidth() end
local function ponto(a)
    local x, y = a:match('(%d+) (%d+)')
    return math.floor(tonumber(x) / ampliado()), math.floor(tonumber(y) / ampliado())
end

-- O dedo e maior que o quadrado: se nao acertou ninguem, procura em volta do toque
local function noToque(x, y)
    local p = { x = x, y = y }
    local pos, tile = mapa:getPosition(p), mapa:getTile(p)
    local c = tile and tile:getTopCreature()
    if c and c ~= eu() then return pos, tile, c end
    local meio = math.floor(mapa:getHeight() / mapa:getVisibleDimension().height * 0.45)
    for _, d in ipairs({ { 0, meio }, { 0, -meio }, { meio, 0 }, { -meio, 0 } }) do
        local t = mapa:getTile({ x = x + d[1], y = y + d[2] })
        local outro = t and t:getTopCreature()
        if outro and outro ~= eu() and outro:isMonster() then return pos, tile, outro end
    end
    return pos, tile
end

local function coisaUtil(tile)
    local u = tile and tile:getTopUseThing()
    if not u or not u:isItem() or u:isGround() and u:getDefaultAction() == 0 then return end
    if u:isContainer() or u:isLyingCorpse() or u:isUsable() or u:isForceUse() or u:getDefaultAction() == 2 or u:getDefaultAction() == 3 then return u end
end

local function usar(u)
    if u:isLyingCorpse() and not u:isPickupable() and not u:getParentContainer() and g_game.getFeature(GameThingQuickLoot) then
        g_game.sendQuickLoot(1, u)
    elseif u:isContainer() then
        abrir(u)
    else
        g_game.use(u)
    end
end

local function comecarUso(fazer)
    usarCom = fazer
    mandar('mira', true)
end

local function tocar(x, y)
    local pos, tile, c = noToque(x, y)
    if usarCom then
        local fazer = usarCom
        usarCom = nil
        mandar('mira', false)
        return fazer(c or tile and tile:getTopCreature(), tile)
    end
    if c then
        if c:isNpc() then
            if distancia(eu():getPosition(), c:getPosition()) <= 3 then return mandar('oi', true) end
        elseif c:isMonster() then
            if g_game.getAttackingCreature() == c then return g_game.cancelAttack() end
            return g_game.attack(c)
        end
    end
    local u = coisaUtil(tile)
    if u then return usar(u) end
    if pos then eu():autoWalk(pos) end
end

local function menu(titulo, opcoes)
    acoes = {}
    local nomes = {}
    for i, o in ipairs(opcoes) do nomes[i], acoes[i] = o[1], o[2] end
    mandar('menu', { titulo = titulo, opcoes = nomes })
end

local function segurar(x, y)
    local pos, tile, c = noToque(x, y)
    c = c or tile and tile:getTopCreature()
    local o, titulo = {}, 'O que fazer?'
    local function por(nome, f) o[#o + 1] = { nome, f } end
    if c and c ~= eu() then
        titulo = utf8(c:getName())
        if c:isNpc() then
            por('Conversar', function() mandar('oi', true) end)
        else
            por(g_game.getAttackingCreature() == c and 'Parar de atacar' or 'Atacar', function()
                if g_game.getAttackingCreature() == c then g_game.cancelAttack() else g_game.attack(c) end
            end)
        end
        por('Seguir', function() g_game.follow(c) end)
        if c:isPlayer() then
            por('Chamar para a party', function() g_game.partyInvite(c:getId()) end)
            por('Entrar na party', function() g_game.partyJoin(c:getId()) end)
        end
        por('Olhar', function() g_game.look(c) end)
    elseif tile then
        local u, v, m = tile:getTopUseThing(), tile:getTopLookThing(), tile:getTopMoveThing()
        if u and u:isItem() then
            if u:isContainer() or u:isLyingCorpse() then
                por('Abrir', function() abrir(u) end)
                if g_game.getFeature(GameThingQuickLoot) then por('Pegar o loot', function() g_game.sendQuickLoot(1, u) end) end
            elseif u:isMultiUse() then
                por('Usar em...', function() comecarUso(function(quem, onde) usarEm(u, quem, onde) end) end)
            else
                por('Usar', function() g_game.use(u) end)
            end
        end
        if m and m:isItem() and m:isPickupable() then
            por('Pegar', function() g_game.move(m, { x = 65535, y = InventorySlotBack, z = 0 }, m:getCount()) end)
        end
        if v then por('Olhar', function() g_game.look(v) end) end
        por('Andar até aqui', function() eu():autoWalk(pos) end)
    end
    if #o > 0 then menu(titulo, o) end
end

-- e3 = equipamento, posicao 3. c0:5 = mala 0, posicao 5
local function acharItem(ref)
    local s = ref:match('^e(%d+)$')
    if s then return eu():getInventoryItem(tonumber(s)) end
    local c, i = ref:match('^c(%d+):(%d+)$')
    c = c and g_game.getContainer(tonumber(c))
    return c and c:getItem(tonumber(i))
end

local function acharLugar(ref)
    local s = ref:match('^e(%d+)$')
    if s then return { x = 65535, y = tonumber(s), z = 0 } end
    local c, i = ref:match('^c(%d+):(%d+)$')
    c = c and g_game.getContainer(tonumber(c))
    return c and c:getSlotPosition(tonumber(i))
end

local function noDepot()
    for _, c in pairs(g_game.getContainers()) do
        if c:getName():lower():find('locker') or c:getName():lower():find('depot') or c:getName():lower():find('inbox') then return true end
    end
end

local function menuItem(ref)
    local i = acharItem(ref)
    if not i then return end
    local o = {}
    local function por(nome, f) o[#o + 1] = { nome, f } end
    if i:isContainer() then
        por('Abrir', function() abrir(i) end)
    elseif i:isMultiUse() then
        por('Usar em mim', function() g_game.useWith(i, eu()) end)
        por('Usar no alvo', function()
            local a = g_game.getAttackingCreature()
            if a then g_game.useWith(i, a) else aviso('Escolha um alvo primeiro.') end
        end)
        por('Usar em...', function() comecarUso(function(quem, onde) usarEm(i, quem, onde) end) end)
    else
        por('Usar', function() g_game.use(i) end)
    end
    if i:getClothSlot() > 0 or i:isAmmo() then
        por(ref:sub(1, 1) == 'e' and 'Tirar' or 'Equipar', function() g_game.equipItem(i) end)
    end
    por('Colocar em um atalho', function() mandar('atalhar', verItem(i)) end)
    if ref:sub(1, 1) == 'c' and noDepot() and i:isPickupable() then
        por('Guardar no stash', function() g_game.stashStowItem(i:getPosition(), i:getId(), i:getCount(), i:getStackPos(), 0) end)
    end
    por('Olhar', function() g_game.look(i) end)
    por('Jogar no chão', function() g_game.move(i, eu():getPosition(), i:getCount()) end)
    menu('', o)
end

local function proximoAlvo()
    local alvos, atual = {}, 0
    for _, m in ipairs(monstros()) do
        if m.c:isMonster() then
            alvos[#alvos + 1] = m.c
            if m.c == g_game.getAttackingCreature() then atual = #alvos end
        end
    end
    if #alvos == 0 then return aviso('Nenhum monstro por perto.') end
    local a = alvos[atual % #alvos + 1]
    if a ~= g_game.getAttackingCreature() then g_game.attack(a) end
end

local function atalho(id, modo)
    id = tonumber(id)
    if modo == 'mim' then
        g_game.useInventoryItemWith(id, eu())
    elseif modo == 'alvo' then
        local a = g_game.getAttackingCreature()
        if not a then return aviso('Escolha um alvo primeiro.') end
        g_game.useInventoryItemWith(id, a)
    elseif modo == 'mira' then
        comecarUso(function(quem, onde)
            local alvo = quem or onde and (onde:getTopMultiUseThing() or onde:getGround())
            if alvo then g_game.useInventoryItemWith(id, alvo) end
        end)
    elseif modo == 'equipar' then
        g_game.equipItemId(id, 0)
    else
        g_game.useInventoryItem(id)
    end
end

-- ------------------------------------------------------------ loja, stash e market
-- O servidor manda os dados; as telas sao do HTML. Aqui ficam as listas de verdade, e o HTML fala pela posicao
local loja, bens, ofertas, lendo, nomesMercado = {}, {}, { {}, {} }, { {}, {} }, {}

local function aoAbrirLoja(itens)
    loja = itens
    local l = {}
    for i, v in ipairs(itens) do l[i] = { v[1]:getId(), utf8(v[2]), v[3] / 100, v[4], v[5], v[1]:isStackable() and 1 or 0 } end
    mandar('loja', l)
end

local function aoContarBens(dinheiro, itens)
    bens = {}
    for _, v in pairs(itens) do bens[v[1]:getId()] = (bens[v[1]:getId()] or 0) + v[2] end
    -- O que esta vestido nao vai para a venda
    for s = 1, 10 do
        local i = eu():getInventoryItem(s)
        if i and bens[i:getId()] and not i:isContainer() then bens[i:getId()] = math.max(0, bens[i:getId()] - i:getCount()) end
    end
    local l = {}
    for id, n in pairs(bens) do l[#l + 1] = { id, n } end
    mandar('bens', { ouro = dinheiro, itens = l })
end

local function aoAbrirStash(itens)
    local l = {}
    for i, v in ipairs(itens) do
        local tipo = g_things.getThingType(v[1], 0)
        l[i] = { v[1], v[2], utf8(tipo and tipo:getName() or '') }
    end
    mandar('stash', l)
end

local function dinheiro()
    return { banco = eu():getResourceBalance(ResourceTypes.BANK_BALANCE), bolsa = eu():getResourceBalance(ResourceTypes.GOLD_EQUIPPED) }
end

local catalogo
local function aoAbrirMercado(noDepot)
    if not catalogo then
        catalogo = {}
        for _, tipo in pairs(g_things.findThingTypeByAttr(ThingAttrMarket, ThingCategoryItem) or {}) do
            local m = tipo:getMarketData()
            if m and m.name and tipo:getId() ~= 49870 and tipo:getId() ~= 14258 then
                catalogo[#catalogo + 1] = { m.showAs, utf8(m.name), m.category, tipo:isStackable() and 1 or 0 }
                nomesMercado[m.showAs] = utf8(m.name)
            end
        end
        table.sort(catalogo, function(a, b) return a[2]:lower() < b[2]:lower() end)
        mandar('catalogo', catalogo)
    end
    local l = {}
    for _, v in pairs(noDepot) do l[#l + 1] = { v[1], #v > 2 and v[2] or 0, v[#v] } end
    mandar('mercado', { depot = l, ouro = dinheiro() })
end

local function aoLerOferta(acao, quanto, conta, id, nome, preco, estado, quando, var, tier)
    table.insert(lendo[acao == 0 and 1 or 2], { acao = acao, n = quanto, conta = conta, id = id, nome = nome, preco = preco, estado = estado, quando = quando, var = var, tier = tier or 0 })
end

local function aoListarOfertas()
    ofertas, lendo = lendo, { {}, {} }
    table.sort(ofertas[1], function(a, b) return a.preco > b.preco end)
    table.sort(ofertas[2], function(a, b) return a.preco < b.preco end)
    local l = { {}, {} }
    for k = 1, 2 do
        for i, o in ipairs(ofertas[k]) do l[k][i] = { n = o.n, nome = utf8(o.nome), preco = o.preco, id = o.id, item = nomesMercado[o.id] or '', quando = os.date('%d/%m %H:%M', o.quando), estado = o.estado, minha = o.nome == eu():getName() } end
    end
    mandar('ofertas', { compra = l[1], venda = l[2], ouro = dinheiro() })
end

local COMANDOS = {
    lojacompra = function(a)
        local i, n, bolsa = a:match('(%d+) (%d+) (%d)')
        if loja[tonumber(i)] then g_game.buyItem(loja[tonumber(i)][1], tonumber(n), false, bolsa == '1') end
    end,
    lojavende = function(a)
        local i, n = a:match('(%d+) (%d+)')
        if loja[tonumber(i)] then g_game.sellItem(loja[tonumber(i)][1], tonumber(n), true) end
    end,
    lojafecha = function() g_game.closeNpcTrade() end,
    stashtira = function(a)
        local id, n = a:match('(%d+) (%d+)')
        g_game.stashWithdraw(tonumber(id), tonumber(n), 1)
    end,
    -- 3 = um item, 2 = minhas ofertas, 1 = historico
    mver = function(a)
        local q, id, tier = a:match('(%d+) (%d+) (%d+)')
        lendo = { {}, {} }
        g_game.browseMarket(tonumber(q), tonumber(id), tonumber(tier))
    end,
    maceita = function(a)
        local k, i, n = a:match('(%d) (%d+) (%d+)')
        local o = ofertas[tonumber(k)][tonumber(i)]
        if o then g_game.acceptMarketOffer(o.quando, o.conta, tonumber(n)) end
    end,
    mcancela = function(a)
        local k, i = a:match('(%d) (%d+)')
        local o = ofertas[tonumber(k)][tonumber(i)]
        if o then g_game.cancelMarketOffer(o.quando, o.conta) end
    end,
    mcria = function(a)
        local acao, id, tier, n, preco, anonimo = a:match('(%d) (%d+) (%d+) (%d+) (%d+) (%d)')
        g_game.createMarketOffer(tonumber(acao), tonumber(id), tonumber(tier), tonumber(n), tonumber(preco), tonumber(anonimo))
    end,
    mfecha = function() g_game.leaveMarket() end,
    anda = function(d) direcao = tonumber(d) end,
    para = function() direcao = nil end,
    toque = function(a) tocar(ponto(a)) end,
    segura = function(a) segurar(ponto(a)) end,
    opcao = function(i) local f = acoes[tonumber(i)] acoes = {} if f then f() end end,
    item = function(ref)
        local i = acharItem(ref)
        if i and i:isContainer() then abrir(i) else menuItem(ref) end
    end,
    menuitem = menuItem,
    mover = function(a)
        local de, para = a:match('^(%S+) (.+)$')
        local i = acharItem(de)
        local chao, x, y = para:match('^m%d+ %d+$')
        if chao then x, y = ponto(para) end
        local pos
        if chao then pos = mapa:getPosition({ x = x, y = y }) else pos = acharLugar(para) end
        if i and pos then g_game.move(i, pos, i:getCount()) end
    end,
    fecha = function(id) local c = g_game.getContainer(tonumber(id)) if c then g_game.close(c) end end,
    sobe = function(id) local c = g_game.getContainer(tonumber(id)) if c then g_game.openParent(c) end end,
    pagina = function(a)
        local id, i = a:match('(%d+) (%d+)')
        g_game.seekInContainer(tonumber(id), tonumber(i))
    end,
    mochila = function()
        local i = eu():getInventoryItem(InventorySlotBack)
        if not i then return aviso('Você não tem mochila.') end
        g_game.open(i)
        -- Logo depois de outra acao o servidor recusa: tenta mais uma vez
        scheduleEvent(function()
            local de_novo = g_game.isOnline() and next(g_game.getContainers()) == nil and eu():getInventoryItem(InventorySlotBack)
            if de_novo then g_game.open(de_novo) end
        end, 900)
    end,
    proximo = proximoAlvo,
    ataca = function(id)
        local c = g_map.getCreatureById(tonumber(id))
        if not c then return end
        if c:isNpc() then return mandar('oi', true) end
        if g_game.getAttackingCreature() == c then g_game.cancelAttack() else g_game.attack(c) end
    end,
    solta = function() g_game.cancelAttackAndFollow() usarCom = nil end,
    cancelamira = function() usarCom = nil mandar('mira', false) end,
    fala = function(t) g_game.talk(latin(t)) end,
    -- Depois do cumprimento, o NPC so ouve o que vai direto para ele
    falanpc = function(t) g_game.talkPrivate(MessageModes.NpcTo, 'NPC', latin(t)) end,
    atalho = function(a) atalho(a:match('^(%d+) (%a+)$')) end,
    luta = function(m) g_game.setFightMode(tonumber(m)) end,
    perseguir = function(m) g_game.setChaseMode(tonumber(m)) end,
    seguro = function(m) g_game.setSafeFight(m == '1') end,
    roupa = function() entrouAgora = false g_game.requestOutfit() end,
    renascer = function() CharacterList.doLogin() end,
    sair = function() g_game.safeLogout() end,
    nomes = function(m) mapa:setDrawNames(m == '1') mapa:setDrawHealthBars(m == '1') end,
    girou = function() ajustarMapa() end,
    tudo = function() ultimo = {} magias() end,
    abremochila = function() if next(g_game.getContainers()) == nil then local i = eu():getInventoryItem(InventorySlotBack) if i then g_game.open(i) end end end
}

-- Trocamos quem recebe estes avisos: as janelas do cliente nao abrem, e devolvemos tudo ao sair
local DONOS = { onOpenNpcTrade = aoAbrirLoja, onPlayerGoods = aoContarBens, onCloseNpcTrade = function() mandar('loja', false) end,
    onSupplyStashEnter = aoAbrirStash, onMarketEnter = aoAbrirMercado, onMarketReadOffer = aoLerOferta, onMarketBrowse = aoListarOfertas,
    onMarketDetail = function() end, onMarketLeave = function() mandar('mercado', false) end }
local antes = {}

local function ouvir()
    for _ = 1, 10 do
        local f = io.open('/k/' .. proximo, 'r')
        if not f then break end
        local t = f:read('*a')
        f:close()
        os.remove('/k/' .. proximo)
        proximo = proximo + 1
        local nome, resto = t:match('^(%a+) ?(.*)$')
        if COMANDOS[nome] then
            local ok, erro = pcall(COMANDOS[nome], resto)
            if not ok then print('HUD ' .. t .. ': ' .. tostring(erro)) end
        end
    end
    if direcao then modules.game_walk.smartWalk(direcao) end
end

-- ------------------------------------------------------------ liga e desliga

function aoFalar(nome, nivel, modo, texto, canal)
    mandar('fala', { de = utf8(nome), modo = modo, texto = utf8(texto), canal = canal or 0 })
end
function aoEsperar(id, ms) mandar('espera', { magia = id, ms = ms }) end
function aoEsperarGrupo(id, ms) mandar('espera', { grupo = id, ms = ms }) end
function aoMorrer()
    direcao = nil
    mandar('morreu', true)
    addEvent(function() modules.game_playerdeath.destroyWindows() end)
end
function aoGirar() ajustarMapa() end

function ligarHud()
    mapa = modules.game_interface.getMapPanel()
    base, ultimo, nivelMagias, catalogo = {}, {}, nil, nil
    modules.game_interface.setupViewMode(2)
    -- So o desenho antigo que ja esta na tela some. O que aparecer depois (imbuir, janelas do servidor...) e janela de verdade
    for _, f in ipairs(g_ui.getRootWidget():getChildren()) do if f:isVisible() and f:getId() ~= 'topMenu' then base[f:getId()] = f end end
    local barra = g_ui.getRootWidget():getChildById('topMenu')
    if barra then barra:setOpacity(0) barra:setPhantom(true) end
    -- Personagem novo: o servidor abre a janela de roupa sozinha. No celular ela so abre pelo menu
    entrouAgora = true
    scheduleEvent(function() entrouAgora = false end, 4000)
    -- As malas aparecem no HTML; as janelas do cliente ficariam presas em paineis escondidos
    local m = modules.game_containers
    disconnect(Container, { onOpen = m.onContainerOpen, onClose = m.onContainerClose, onSizeChange = m.onContainerChangeSize, onUpdateItem = m.onContainerUpdateItem })
    local opcoes = modules.client_options
    for _, n in ipairs({ 'creatureInformationScale', 'staticTextScale', 'animatedTextScale' }) do opcoes.setOption(n, 3) end
    -- Tela de celular na rua: caverna um pouco mais clara
    opcoes.setOption('ambientLight', 45)
    -- Alguns modulos so se registram depois de nos, ao entrar no mundo: troca quando todos ja estiverem la
    scheduleEvent(function()
        if not ciclo then return end
        for nome, f in pairs(DONOS) do
            antes[nome] = g_game[nome]
            g_game[nome] = f
        end
        if invalidateEventCache then invalidateEventCache() end
    end, 300)
    textoAntes = g_game.onTextMessage
    g_game.onTextMessage = function(modo, texto)
        mandar('texto', { modo = modo, texto = utf8(texto) })
        if modo == 40 then return end -- recado do market: o cliente abriria uma janela
        return textoAntes(modo, texto)
    end
    connect(g_game, { onTalk = aoFalar, onSpellCooldown = aoEsperar, onSpellGroupCooldown = aoEsperarGrupo, onDeath = aoMorrer })
    connect(g_ui.getRootWidget(), { onGeometryChange = aoGirar })
    ciclo = cycleEvent(ouvir, 30)
    cicloDados = cycleEvent(function()
        if entrouAgora then modules.game_outfit.destroy() end
        limpar()
        atualizar()
    end, 150)
    limpar()
    ajustarMapa()
    scheduleEvent(ajustarMapa, 400)
    mandar('entrou', true)
end

function desligarHud()
    if not ciclo then return end
    removeEvent(ciclo)
    removeEvent(cicloDados)
    ciclo, direcao = nil, nil
    g_game.onTextMessage = textoAntes
    for nome in pairs(DONOS) do if antes[nome] then g_game[nome] = antes[nome] end end
    antes = {}
    disconnect(g_game, { onTalk = aoFalar, onSpellCooldown = aoEsperar, onSpellGroupCooldown = aoEsperarGrupo, onDeath = aoMorrer })
    disconnect(g_ui.getRootWidget(), { onGeometryChange = aoGirar })
    mandar('saiu', true)
end
