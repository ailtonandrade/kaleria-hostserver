// HUD de celular: desenha a tela e conversa com hud.lua.
// Jogo -> aqui: linhas "KUI:tipo json". Aqui -> jogo: arquivos /k/1, /k/2... no disco virtual.
window.Hud = (() => {
  const I = {
    menu: '<path d="M4 7h16M4 12h16M4 17h16"/>', x: '<path d="M6 6l12 12M18 6L6 18"/>', sobe: '<path d="M12 19V6M6 11l6-6 6 6"/>', mais: '<path d="M12 6v12M6 12h12"/>',
    armadura: '<path d="M8 4l4 2 4-2 4 3-2 5v7l-6 2-6-2v-7L4 7zM12 6v15M8 12h8"/>',
    mala: '<path d="M6 10a6 6 0 0112 0v9a1 1 0 01-1 1H7a1 1 0 01-1-1zM9.5 5V4a2.5 2.5 0 015 0v1M9 14h6v3H9z"/>',
    espadas: '<path d="M5 4l11 11M19 4L8 15M14 17l3-3M16 16l4 4M10 17l-3-3M8 16l-4 4"/>', chat: '<path d="M4 6h16v10h-9l-4 4v-4H4zM8 10h8M8 13h5"/>',
    barras: '<path d="M5 20v-6M10 20V9M15 20v-9M20 20V4"/>', olho: '<path d="M2.5 12S6 6 12 6s9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6z"/><circle cx="12" cy="12" r="2.6"/>',
    perto: '<circle cx="12" cy="12" r="8"/><path d="M12 2v5M12 17v5M2 12h5M17 12h5"/>', elmo: '<path d="M5 19v-7a7 7 0 0114 0v7l-4-2v-5H9v5z"/>',
    colar: '<path d="M6 4c0 8 12 8 12 0M12 10v3"/><circle cx="12" cy="16" r="3"/>', mao: '<path d="M6 18L18 6M15 5l4 4M7 14l3 3"/>',
    escudo: '<path d="M12 3l7 3v6c0 5-4 8-7 9-3-1-7-4-7-9V6z"/>', calca: '<path d="M7 4h10l1 16h-4l-2-10-2 10H6z"/>', bota: '<path d="M8 4h6v9l5 3v3H8z"/>',
    anel: '<circle cx="12" cy="14" r="6"/><path d="M9.5 5h5L12 8z"/>', flecha: '<path d="M4 20L20 4M20 4h-6M20 4v6M4 20v-4M4 20h4"/>',
    auto: '<path d="M12 3.5V7M5.5 7h13v11h-13zM2.5 11v4M21.5 11v4M9.3 11.3v1.4M14.7 11.3v1.4M9.5 15.3h5"/>',
    segue: '<circle cx="13" cy="4.5" r="1.8"/><path d="M12 9l-4 2-1 3M12 9l1 5 3 2 1 4M13 14l-3 3-3 3M12 9l4 3 3-1"/>'
  }
  const svg = n => `<svg viewBox="0 0 24 24">${I[n]}</svg>`
  const h = (tag, p = {}, ...fs) => {
    const e = document.createElement(tag)
    for (const [k, v] of Object.entries(p)) k === 'html' ? e.innerHTML = v : k === 'class' ? e.className = v : k.startsWith('on') ? e[k] = v : e.setAttribute(k, v)
    e.append(...fs.filter(f => f != null))
    return e
  }
  const q = s => hud.querySelector(s)
  const lista = d => Array.isArray(d) ? d : []
  const cor = p => p > 60 ? '#57a04a' : p > 30 ? '#d9a13a' : '#d0402f'
  const num = n => Number(n || 0).toLocaleString('pt-BR')
  const tremer = ms => { try { navigator.vibrate?.(ms) } catch { } }
  const prender = (e, ev) => { try { e.setPointerCapture(ev.pointerId) } catch { } }
  const lado = () => innerWidth > innerHeight ? 'd' : 'v'

  let morto = false, escalaNormal = 1, janelaAgora = [0, 0], hud, seq = 1, chave = 'hud', folhaIcones = null, larguraIcones = 1, magias = [], todasMagias = []
  const esperas = new Map(), linhas = []
  const E = { vida: {}, equip: [], malas: [], perto: [], alvo: {}, skills: { lista: [] }, modo: {} }
  let C = { joy: true, atalhos: true, barras: true, nomes: true, avisos: true, avisoLoot: false, canhoto: false, tam: 'm', qtd: 9, ver: 0, ats: null, pos: {}, mini: true, zoom: 1, auto: null, loot: null, ajuda: false }
  const salvar = () => localStorage.setItem(chave, JSON.stringify(C))
  const jogo = t => FS.writeFile('/k/' + seq++, t)
  const img = i => h('img', { class: 'ic', src: `/item/${i[0]}-${i[1]}.png`, draggable: 'false', alt: '' })
  const ponto = (x, y) => `${Math.round(x * Module.escala)} ${Math.round(y * Module.escala)}`

  // ---------------------------------------------------------------- gestos
  // Toque curto, segurar e (se der) arrastar, com o mesmo codigo para dedo e mouse
  // O navegador ainda manda um clique depois do toque; sem isto ele cairia na janela que acabou de abrir e a fecharia
  function engolirClique() {
    const come = ev => { ev.stopPropagation(); ev.preventDefault(); fim() }
    const fim = () => { clearTimeout(t); removeEventListener('click', come, true); removeEventListener('pointerdown', fim, true) }
    const t = setTimeout(fim, 400)
    addEventListener('click', come, true)
    addEventListener('pointerdown', fim, true)
  }
  function gesto(e, { toque, segura, arrasta }) {
    e.addEventListener('pointerdown', ev => {
      if (ev.button) return
      const x = ev.clientX, y = ev.clientY
      let feito = false, andou = false, fantasma = null
      const t = setTimeout(() => { if (!andou && segura) { feito = true; tremer(12); segura(x, y) } }, e.matches('.at') ? 650 : 380)
      const mover = m => {
        if (m.pointerId !== ev.pointerId) return
        if (!andou && Math.hypot(m.clientX - x, m.clientY - y) > 11) {
          andou = true
          clearTimeout(t)
          if (arrasta && !feito) document.body.append(fantasma = h('div', { id: 'fantasma' }, arrasta.imagem()))
        }
        if (fantasma) { fantasma.style.left = m.clientX + 'px'; fantasma.style.top = m.clientY + 'px'; arrasta.sobre(m.clientX, m.clientY) }
      }
      const soltar = m => {
        if (m.pointerId !== ev.pointerId) return
        clearTimeout(t)
        if (m.type === 'pointerup') engolirClique()
        removeEventListener('pointermove', mover)
        removeEventListener('pointerup', soltar)
        removeEventListener('pointercancel', soltar)
        if (fantasma) { fantasma.remove(); arrasta.solta(m.clientX, m.clientY, m.type === 'pointerup') }
        else if (!feito && !andou && m.type === 'pointerup') toque?.(x, y)
      }
      addEventListener('pointermove', mover)
      addEventListener('pointerup', soltar)
      addEventListener('pointercancel', soltar)
    })
    return e
  }

  // Igual ao mapa: um toque olha, dois toques usam ou abrem
  let vez = {}
  function tocarItem(ref) {
    const dois = vez.ref === ref && performance.now() - vez.t < 330
    clearTimeout(vez.id)
    if (dois) { vez = {}; return jogo('item ' + ref) }
    vez = { ref, t: performance.now(), id: setTimeout(() => jogo('olha ' + ref), 330) }
  }

  // Solta o que veio na ponta do dedo: em um lugar de mochila, atalho ou no chao
  function soltarEm(x, y, item, mover) {
    const a = document.elementFromPoint(x, y), v = a?.closest('[data-ref]'), t = a?.closest('[data-at]'), mala = a?.closest('.mala')
    if (t && item) escolherModo(+t.dataset.at, item)
    else if (v) mover(v.dataset.ref)
    else if (mala) mover([...mala.querySelectorAll('[data-ref]')].pop()?.dataset.ref || `c${mala.id.slice(4)}:0`)
    else if (a?.id === 'toque' || a?.closest('#zona')) mover('m' + ponto(x, y))
  }

  // ---------------------------------------------------------------- toques no mapa
  // O jogo responde (namao) se ha algo que se arrasta naquele ponto
  let mao = null, ultimo = { t: 0, x: 0, y: 0 }
  const ehSegundo = (x, y) => performance.now() - ultimo.t < 330 && Math.hypot(x - ultimo.x, y - ultimo.y) < 42
  function tocarMapa(x, y, segundo) {
    document.activeElement?.blur?.()
    if (segundo) { ultimo.t = 0; return jogo('duplo') }
    ultimo = { t: performance.now(), x, y }
    jogo('toque ' + ponto(x, y))
  }
  function pegarDoMapa(x, y, achou) { mao = { x, y, achou }; jogo('pega ' + ponto(x, y)) }
  function moverMao(x, y) {
    if (!mao) return
    mao.x = x; mao.y = y
    if (!mao.e) return
    mao.e.style.left = x + 'px'; mao.e.style.top = y + 'px'
    hud.querySelectorAll('.sobre').forEach(s => s.classList.remove('sobre'))
    document.elementFromPoint(x, y)?.closest('.vaga,.at')?.classList.add('sobre')
  }
  function largarMao(valeu) {
    if (!mao) return
    if (valeu && !mao.e) { mao.soltou = true; return } // a resposta do jogo ainda nao chegou
    const m = mao
    mao = null
    m.e?.remove()
    hud.querySelectorAll('.sobre').forEach(s => s.classList.remove('sobre'))
    if (valeu) soltarEm(m.x, m.y, m.item, r => jogo('larga ' + r))
  }
  function naMao(d) {
    if (!mao) return
    if (!d.id && !d.nome) { mao = null; return }
    mao.item = d.id ? [d.id, d.n] : null
    document.body.append(mao.e = h('div', { id: 'fantasma' }, d.id ? img(mao.item) : h('b', {}, d.nome)))
    mao.achou?.()
    tremer(8)
    moverMao(mao.x, mao.y)
    if (mao.soltou) largarMao(true)
  }
  function areaDoMapa() {
    const e = h('div', { id: 'toque' })
    e.addEventListener('pointerdown', ev => {
      if (ev.button) return
      const x = ev.clientX, y = ev.clientY, segundo = ehSegundo(x, y)
      let andou = false, feito = false
      if (segundo) jogo('segundo')
      prender(e, ev)
      const t = setTimeout(() => { feito = true; tremer(14); jogo('segura ' + (segundo ? 'antes' : ponto(x, y))) }, segundo ? 450 : 800)
      const mover = m => {
        if (m.pointerId !== ev.pointerId || feito) return
        if (!andou && Math.hypot(m.clientX - x, m.clientY - y) > 11) { andou = true; clearTimeout(t); pegarDoMapa(x, y) }
        if (andou) moverMao(m.clientX, m.clientY)
      }
      const fim = m => {
        if (m.pointerId !== ev.pointerId) return
        clearTimeout(t)
        e.removeEventListener('pointermove', mover); e.removeEventListener('pointerup', fim); e.removeEventListener('pointercancel', fim)
        const valeu = m.type === 'pointerup'
        if (valeu) engolirClique()
        if (andou) largarMao(valeu); else if (!feito && valeu) tocarMapa(x, y, segundo)
      }
      e.addEventListener('pointermove', mover); e.addEventListener('pointerup', fim); e.addEventListener('pointercancel', fim)
    })
    return e
  }
  function ajudaToques() {
    folha('Controle clássico', c => c.append(...[['Um toque', 'Anda até o lugar ou ataca o monstro. Na mochila, olha o item.'], ['Dois toques', 'Usa: come, abre porta e mochila, puxa alavanca, pega o loot.'],
      ['Um toque e segurar', 'Abre as opções: olhar, seguir, usar em... Só segurar também abre.'], ['Arrastar', 'Leva o item para a mochila, para o chão ou para um atalho. Em cima do direcional, segure um instante antes de arrastar.']]
      .map(([t, d]) => h('div', { class: 'toques' }, h('b', {}, t), h('span', {}, d))), h('button', { class: 'ouro largo', onclick: tirarFolha }, 'Entendi')))
  }

  // Um lugar de item: um toque olha, dois usam ou abrem, segurar mostra opcoes, arrastar move
  function vaga(ref, item, icone) {
    const e = h('div', { class: 'vaga' + (item ? ' cheia' : ''), 'data-ref': ref, html: item || !icone ? '' : svg(icone) })
    if (!item) return e
    e.append(img(item))
    if (item[1] > 1) e.append(h('span', { class: 'qt' }, String(item[1])))
    const limpar = () => hud.querySelectorAll('.sobre').forEach(s => s.classList.remove('sobre'))
    return gesto(e, {
      toque: () => tocarItem(ref), segura: () => { clearTimeout(vez.id); jogo('menuitem ' + ref) },
      arrasta: {
        imagem: () => img(item),
        sobre: (x, y) => { limpar(); document.elementFromPoint(x, y)?.closest('.vaga,.at')?.classList.add('sobre') },
        solta: (x, y, valeu) => {
          limpar()
          if (valeu) soltarEm(x, y, item, r => { if (r !== ref) jogo(`mover ${ref} ${r}`) })
        }
      }
    })
  }

  // ---------------------------------------------------------------- paineis
  const fechar = f => h('button', { html: svg('x'), 'aria-label': 'Fechar', onclick: f })

  function painel(id, titulo, classe, botoes) {
    const b = h('b', {}, titulo), cab = h('header', {}, b, ...botoes), corpo = h('div', { class: 'corpo' })
    const p = h('section', { class: 'painel ' + classe, id }, cab, corpo)
    p.corpo = corpo
    p.titulo = b
    // O painel muda de lugar puxando pelo titulo, e lembra onde ficou em pe e deitado
    if (!fixo(p)) cab.addEventListener('pointerdown', ev => {
      if (ev.target.closest('button')) return
      const r = p.getBoundingClientRect(), dx = ev.clientX - r.left, dy = ev.clientY - r.top
      prender(cab, ev)
      cab.onpointermove = m => colocar(p, m.clientX - dx, m.clientY - dy)
      cab.onpointerup = cab.onpointercancel = () => {
        cab.onpointermove = null
        const n = p.getBoundingClientRect()
        C.pos[lado() + id] = [n.left, n.top]
        salvar()
      }
    })
    return p
  }

  // A folha de baixo e as telas cheias (market, loja, stash, NPC) tem lugar certo
  const fixo = p => /^(folha|t-.*)$/.test(p.id)

  function colocar(p, x, y) {
    Object.assign(p.style, { transform: 'none', right: 'auto', bottom: 'auto', left: Math.max(0, Math.min(innerWidth - p.offsetWidth, x)) + 'px', top: Math.max(0, Math.min(innerHeight - (p.matches('.painel') ? 44 : p.offsetHeight), y)) + 'px' })
  }

  function noLugar(p) {
    if (fixo(p)) return
    for (const k of ['left', 'top', 'right', 'bottom', 'transform']) p.style[k] = ''
    const l = C.pos[lado() + p.id]
    if (l) return colocar(p, ...l)
    // Equipamento e Por perto abrem do lado do minimapa, nunca em cima dele
    const mini = /^p-(equip|perto)$/.test(p.id) && C.mini && q('#mini').getBoundingClientRect()
    if (mini?.width) {
      const r = p.getBoundingClientRect()
      if (r.left < mini.right && r.right > mini.left && r.top < mini.bottom && r.bottom > mini.top) return lado() === 'v' ? colocar(p, r.left, mini.bottom + 8) : colocar(p, mini.right + 8, r.top)
    }
    const n = [...hud.querySelectorAll('.mala')].indexOf(p)
    if (n > 0) lado() === 'v'
      // Duas cabem lado a lado, se o equipamento nao estiver na esquerda
      ? q('#p-equip,#p-perto') ? p.style.top = `calc(var(--t) + ${56 + n * 46}px)` : (n % 2 && (p.style.right = 'calc(var(--r) + 9px + 4*var(--v) + 28px)'), p.style.top = `calc(var(--t) + ${56 + (n >> 1) * 46}px)`)
      : p.style.right = `calc(var(--r) + ${58 + n * 182}px)`
  }

  const PAINEIS = {
    equip: {
      nome: 'Equipamento', desenha(c) {
        const s = (n, i) => vaga('e' + n, E.equip[n - 1], i), m = E.modo, luta = m.luta || 2
        const b = (html, ligado, f) => h('button', { class: 'moldura' + (ligado ? ' ligado' : ''), html, onclick: f })
        c.replaceChildren(
          h('div', { class: 'eq' },
            h('div', { class: 'bonecos' }, s(2, 'colar'), s(1, 'elmo'), s(3, 'mala'), s(6, 'mao'), s(4, 'armadura'), s(5, 'escudo'), s(9, 'anel'), s(7, 'calca'), s(10, 'flecha'), h('i'), s(8, 'bota'), h('i')),
            h('div', { class: 'lado' },
              b(svg('espadas') + ['', 'Ataque', 'Meio', 'Defesa'][luta], true, () => jogo('luta ' + (luta % 3 + 1))),
              b(svg('segue') + (m.seguir ? 'Segue' : 'Parado'), m.seguir, () => jogo('perseguir ' + (m.seguir ? 0 : 1))),
              b('PvP<br>' + (m.seguro ? 'não' : 'SIM'), !m.seguro, () => jogo('seguro ' + (m.seguro ? 0 : 1))))),
          h('div', { class: 'rodape' }, h('span', {}, 'Cap. ', h('b', {}, num(E.vida.cap))), h('span', {}, 'Alma ', h('b', {}, num(E.vida.soul)))))
      }
    },
    perto: {
      nome: 'Por perto', desenha(c) {
        if (!E.perto.length) return c.replaceChildren(h('p', { class: 'vazia' }, 'Ninguém por perto.'))
        c.replaceChildren(...E.perto.map(b => {
          const i = h('i')
          i.style.cssText = `width:${b.hp}%;background:${cor(b.hp)}`
          return h('button', { class: `bicho ${b.t}${b.id === E.alvo.id ? ' alvo' : ''}`, onclick: () => jogo('ataca ' + b.id) }, h('b', {}, b.nome), b.t === 'n' ? null : h('div', {}, i))
        }))
      }
    },
    skills: {
      nome: 'Habilidades', desenha(c) {
        const s = E.skills, st = s.stamina || 0
        c.replaceChildren(
          h('div', { class: 'rodape', style: 'margin:0 0 12px' }, h('span', {}, 'Experiência ', h('b', {}, num(s.xp))), h('span', {}, 'Stamina ', h('b', {}, `${st / 60 | 0}:${String(st % 60).padStart(2, '0')}`))),
          ...s.lista.map(([n, v, p]) => {
            const i = h('i')
            i.style.width = porcento(p) + '%'
            return h('div', { class: 'sk' }, h('span', {}, n), h('b', {}, String(v)), h('div', {}, i))
          }))
      }
    },
    menu: {
      nome: 'Menu', desenha(c) {
        const refazer = () => { salvar(); aplicar(); desenharAtalhos(); pecasNoLugar(); PAINEIS.menu.desenha(c) }
        const chave = (n, k) => h('div', { class: 'linha' }, n, h('button', { class: 'chave', role: 'switch', 'aria-checked': String(!!C[k]), 'aria-label': n, onclick: () => { C[k] = !C[k]; refazer() } }))
        const opcoes = (n, k, l) => h('div', { class: 'linha' }, n, h('div', { class: 'opcs' }, ...l.map(([v, t]) => h('button', { class: C[k] === v ? 'ligado' : '', onclick: () => { C[k] = v; refazer() } }, t))))
        const botao = (n, f) => h('button', { class: 'largo moldura', onclick: f }, n)
        c.replaceChildren(
          ...[['Mini mapa', 'mini'], ['Direcional', 'joy'], ['Atalhos', 'atalhos'], ['Vida e mana', 'barras'], ['Nomes no mapa', 'nomes'], ['Mensagens na tela', 'avisos'], ['Loot na tela', 'avisoLoot'], ['Modo canhoto', 'canhoto']].map(x => chave(...x)),
          opcoes('Tamanho dos atalhos', 'tam', [['p', 'P'], ['m', 'M'], ['g', 'G']]),
          opcoes('Quantos atalhos', 'qtd', [[6, '6'], [9, '9'], [12, '12']]),
          botao('Loot: o que pegar e onde guardar', () => { alternar('menu'); abrirLoot() }),
          botao('Ajuda dos toques', () => { alternar('menu'); ajudaToques() }),
          botao('Trocar roupa', () => { alternar('menu'); jogo('roupa') }),
          ...(document.documentElement.requestFullscreen ? [botao('Tela cheia', () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen())] : []),
          botao('Arrumar a tela', arrumar),
          botao('Voltar tudo ao lugar', () => { C.pos = {}; salvar(); hud.querySelectorAll('.painel').forEach(noLugar); pecasNoLugar() }),
          botao('Trocar de personagem', () => { alternar('menu'); jogo('sair') }))
      }
    }
  }
  const porcento = p => Math.min(100, p > 100 ? p / 100 : p)
  const redesenhar = n => { const p = q('#p-' + n); if (p) PAINEIS[n].desenha(p.corpo) }

  function alternar(n) {
    const p = q('#p-' + n)
    if (p) p.remove()
    else {
      // Dois paineis do mesmo canto nao ficam um em cima do outro
      for (const par of [['menu', 'skills'], ['equip', 'perto']]) if (par.includes(n)) for (const o of par) q('#p-' + o)?.remove()
      const novo = painel('p-' + n, PAINEIS[n].nome, '', [fechar(() => alternar(n))])
      hud.append(novo)
      PAINEIS[n].desenha(novo.corpo)
      noLugar(novo)
    }
    marcar()
  }

  function marcar() {
    for (const n in PAINEIS) q(`[data-dock=${n}]`).classList.toggle('ligado', !!q('#p-' + n))
    q('[data-dock=mala]').classList.toggle('ligado', E.malas.length > 0)
    q('[data-dock=chat]').classList.toggle('ligado', !!q('#chat'))
  }

  function desenharMalas() {
    const vivas = new Set(E.malas.map(m => 'mala' + m.id))
    hud.querySelectorAll('.mala').forEach(p => vivas.has(p.id) || p.remove())
    for (const m of E.malas) {
      let p = q('#mala' + m.id)
      if (!p) {
        p = painel('mala' + m.id, m.nome, 'mala', [h('button', { class: 'sobe', html: svg('sobe'), 'aria-label': 'Voltar', onclick: () => jogo('sobe ' + m.id) }), fechar(() => jogo('fecha ' + m.id))])
        p.corpo.classList.add('malas')
        hud.append(p)
        noLugar(p)
      }
      p.titulo.textContent = m.nome
      p.querySelector('.sobe').hidden = !m.pai
      const itens = lista(m.itens), antes = p.corpo.scrollTop, [inicio, total] = m.pagina || [0, 0]
      // Container sem tamanho fixo (caixas do depot): sempre sobra lugar para soltar coisas. No correio so o servidor poe
      const correio = /inbox/i.test(m.nome)
      const vagas = !m.pagina ? m.cap : correio ? Math.min(m.cap, total - inicio) : Math.min(m.cap, Math.max(8, Math.ceil((total - inicio + 1) / 4) * 4))
      p.corpo.replaceChildren(h('div', { class: 'grade' }, ...Array.from({ length: Math.max(vagas, itens.length) }, (_, i) => vaga(`c${m.id}:${i}`, itens[i]))))
      if (!vagas && !itens.length) p.corpo.append(h('p', { class: 'vazia' }, correio ? 'Correio vazio. O que você compra no market e as encomendas chegam aqui.' : 'Nada aqui dentro.'))
      if (total > m.cap) p.corpo.append(h('div', { class: 'opcs', style: 'justify-content:center;margin-top:8px' },
        h('button', { onclick: () => jogo(`pagina ${m.id} ${Math.max(0, inicio - m.cap)}`) }, '‹'),
        h('button', { onclick: () => inicio + m.cap < total && jogo(`pagina ${m.id} ${inicio + m.cap}`) }, '›')))
      p.corpo.scrollTop = antes
    }
    marcar()
  }

  // ---------------------------------------------------------------- folha de baixo
  function tirarFolha() { q('#fundo')?.remove(); q('#folha')?.remove() }
  function folha(titulo, montar) {
    tirarFolha()
    const p = painel('folha', titulo, '', [fechar(tirarFolha)])
    hud.append(h('div', { id: 'fundo', onclick: tirarFolha }), p)
    montar(p.corpo, p)
  }

  // ---------------------------------------------------------------- atalhos
  // Cada um: {t:'alvo'} ataca o proximo, {t:'m', m} solta magia, {t:'i', id, modo} usa item, {t:'f', f} fala um texto
  function iconeMagia(i, t) {
    const e = h('div', { class: 'mag' })
    if (folhaIcones) e.style.cssText = `background-image:url(${folhaIcones});background-size:${larguraIcones / 32 * t}px ${t}px;background-position:${-i * t}px 0`
    return e
  }

  function sugerir() {
    const de = g => magias.filter(m => lista(m.g).includes(g))
    const cura = de(2).filter(m => !/Wound|Poison|Burn|Curse|Bleed|Electr|Mass|Party/i.test(m.n)).pop()
    const rapido = magias.filter(m => /Haste|Charge/.test(m.n)).pop()
    C.ats = [{ t: 'alvo' }]
    for (const m of [cura, ...de(1).slice(-4).reverse(), rapido]) if (m) C.ats.push({ t: 'm', m })
    salvar()
  }

  const possuidos = () => [...E.equip, ...E.malas.flatMap(m => lista(m.itens))].filter(Boolean)
  const contar = id => possuidos().reduce((s, i) => s + (i[0] === id ? i[1] : 0), 0)
  const guardar = (n, a) => { C.ats[n] = a; salvar(); desenharAtalhos(); tirarFolha() }

  function usar(a) {
    tremer(6)
    if (a.t === 'f') return dizer(a.f)
    jogo(a.t === 'alvo' ? 'proximo' : a.t === 'm' ? 'fala ' + (a.f || a.m.f) : `atalho ${a.id} ${a.modo}`)
  }

  function desenharAtalhos() {
    if (!C.ats) return
    const g = q('#atalhos'), tam = { p: 38, m: 44, g: 52 }[C.tam]
    g.style.setProperty('--col', lado() === 'd' && C.qtd === 12 ? 4 : 3)
    g.replaceChildren(...Array.from({ length: C.qtd }, (_, n) => {
      const a = C.ats[n], e = h('div', { class: 'at moldura' + (!a ? ' vazio' : a.t === 'alvo' ? ' atacar' : ''), 'data-at': n })
      if (!a || a.t === 'alvo') e.innerHTML = svg(a ? 'espadas' : 'mais')
      else if (a.t === 'm') { e.append(iconeMagia(a.m.i, tam)); if (a.r) e.append(h('span', { class: 'modo' }, a.r)) }
      else if (a.t === 'f') e.append(h('span', { class: 'txt' + (a.f.length > 8 ? ' longo' : '') }, a.f))
      else {
        e.append(img([a.id, 1]))
        if (MODOS[a.modo]) e.append(h('span', { class: 'modo' }, MODOS[a.modo]))
        const tem = contar(a.id)
        if (tem) e.append(h('span', { class: 'qt' }, String(tem)))
      }
      return gesto(e, { toque: () => a ? usar(a) : escolher(n), segura: () => escolher(n) })
    }))
    girarEsperas()
  }

  const MODOS = { mim: 'em mim', alvo: 'alvo', mira: 'mirar', equipar: 'equipar' }
  const FRASES = ['hi', 'trade', 'yes', 'bye', 'deposit all', 'mission', 'heal']

  const GRUPOS = ['Ataque', 'Cura', 'Apoio', 'Criar runas e munição', 'Dos próximos níveis']
  // Estas so funcionam com algo escrito depois
  const PEDEM = { 'exura sio': 'Nome de quem vai ser curado', 'exura gran sio': 'Nome de quem vai ser curado', exiva: 'Nome de quem você procura', 'utevo res': 'Nome do monstro, em inglês', 'utevo res ina': 'Nome do monstro, em inglês', 'exani hur': '' }

  function completar(n, m) {
    const pronto = (texto, r) => guardar(n, { t: 'm', m, f: `${m.f} "${texto}`, r })
    folha(m.n, c => {
      if (m.f === 'exani hur') return c.append(h('button', { class: 'opcao', onclick: () => pronto('up', 'subir') }, 'Subir'), h('button', { class: 'opcao', onclick: () => pronto('down', 'descer') }, 'Descer'))
      const campo = h('input', { class: 'campo', placeholder: PEDEM[m.f], maxlength: '30', autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false', enterkeyhint: 'done' })
      const ok = e => { e.preventDefault(); const t = campo.value.replace(/"/g, '').trim(); if (t) pronto(t, t.split(' ')[0].slice(0, 8)) }
      c.append(h('p', { class: 'vazia' }, 'O atalho vai falar a magia já com este nome.'), h('form', { class: 'juntos', onsubmit: ok }, campo, h('button', { class: 'ouro' }, 'Salvar')))
    })
  }

  function escolher(n, aba = 'm') {
    folha('O que vai neste atalho?', (c, p) => {
      const b = (k, t) => h('button', { class: 'moldura' + (k === aba ? ' ligado' : ''), onclick: () => escolher(n, k) }, t)
      p.insertBefore(h('div', { class: 'abas' }, b('m', 'Magias'), b('i', 'Itens'), b('f', 'Texto'), b('o', 'Outros')), c)
      if (aba === 'm') {
        if (!todasMagias.length) return c.append(h('p', { class: 'vazia' }, 'A sua vocação não tem magias.'))
        const tipo = m => m.falta ? 4 : m.cria ? 3 : lista(m.g).includes(1) ? 0 : lista(m.g).includes(2) ? 1 : 2
        GRUPOS.forEach((titulo, t) => {
          const ms = todasMagias.filter(m => tipo(m) === t)
          if (ms.length) c.append(h('h4', { class: 'grupo' }, titulo), ...ms.map(m => h('button', { class: 'magia' + (m.falta ? ' falta' : ''), onclick: () => m.f in PEDEM ? completar(n, m) : guardar(n, { t: 'm', m }) },
            iconeMagia(m.i, 36), h('span', {}, m.n, h('small', {}, m.f)), h('em', {}, m.falta ? 'nível ' + m.lv : m.mp + ' mana'))))
        })
      } else if (aba === 'i') {
        // Mochila fechada: abre sozinha, e a lista se completa quando ela chega
        if (!E.malas.length) { jogo('abremochila'); setTimeout(() => q('#folha .itens') && E.malas.length && escolher(n, 'i'), 900) }
        const vistos = new Map(possuidos().map(i => [i[0], i]))
        c.append(h('p', { class: 'vazia' }, 'Escolha um item equipado ou da mochila. Depois você diz como usar.'),
          h('div', { class: 'grade itens', style: 'grid-template-columns:repeat(auto-fill,var(--v))' }, ...[...vistos.values()].map(i => h('div', { class: 'vaga cheia', onclick: () => escolherModo(n, i) }, img(i)))))
      } else if (aba === 'f') {
        const campo = h('input', { class: 'campo', placeholder: 'Texto que vai ser falado', maxlength: '100', autocomplete: 'off', autocapitalize: 'off', enterkeyhint: 'done' })
        campo.value = C.ats[n]?.t === 'f' ? C.ats[n].f : ''
        const ok = e => { e.preventDefault(); const f = campo.value.trim(); if (f) guardar(n, { t: 'f', f }) }
        c.append(h('p', { class: 'vazia' }, 'Um toque no atalho e o seu personagem fala isto.'), h('form', { class: 'juntos', onsubmit: ok }, campo, h('button', { class: 'ouro' }, 'Salvar')),
          h('div', { class: 'fichas' }, ...FRASES.map(f => h('button', { class: 'ficha', onclick: () => guardar(n, { t: 'f', f }) }, f))))
      } else c.append(h('button', { class: 'opcao', onclick: () => guardar(n, { t: 'alvo' }) }, 'Atacar o próximo monstro'), h('button', { class: 'opcao', onclick: () => guardar(n, null) }, 'Deixar vazio'))
    })
  }

  function escolherModo(n, item) {
    const l = [...(item[3] ? [['Usar em mim', 'mim'], ['Usar no alvo', 'alvo'], ['Escolher onde usar', 'mira']] : [['Usar', 'usar']]), ...(item[4] ? [['Equipar ou tirar', 'equipar']] : [])]
    folha('Como usar?', c => c.append(...l.map(([t, modo]) => h('button', { class: 'opcao', onclick: () => guardar(n, { t: 'i', id: item[0], modo }) }, t))))
  }

  // Veio do menu de um item: escolhe em qual atalho ele fica
  function atalhar(item) {
    folha('Em qual atalho?', c => c.append(h('div', { class: 'grade escolha', style: 'grid-template-columns:repeat(3,56px)' }, ...Array.from({ length: C.qtd }, (_, n) => {
      const a = C.ats[n], e = h('button', { class: 'at moldura' + (a ? '' : ' vazio'), onclick: () => escolherModo(n, item) })
      if (!a || a.t === 'alvo') e.innerHTML = svg(a ? 'espadas' : 'mais')
      else e.append(a.t === 'm' ? iconeMagia(a.m.i, 52) : a.t === 'f' ? h('span', { class: 'txt' }, a.f) : img([a.id, 1]))
      return e
    }))))
  }

  // Tempo de espera das magias, desenhado em cima do botao
  let girando = false
  function girarEsperas() {
    const agora = performance.now()
    let vivo = false
    for (const e of q('#atalhos').children) {
      const a = C.ats[e.dataset.at]
      let w = null, o = e.querySelector('em')
      if (a?.t === 'm') for (const k of ['m' + a.m.id, ...lista(a.m.g).map(g => 'g' + g)]) {
        const x = esperas.get(k)
        if (x && x.fim > agora && (!w || x.fim > w.fim)) w = x
      }
      if (!w) { o?.remove(); continue }
      vivo = true
      if (!o) e.append(o = h('em'))
      const falta = w.fim - agora
      o.style.setProperty('--p', falta / w.ms * 100 + '%')
      o.textContent = falta > 950 ? Math.ceil(falta / 1000) : ''
    }
    if (vivo && !girando) { girando = true; requestAnimationFrame(() => { girando = false; girarEsperas() }) }
  }

  // ---------------------------------------------------------------- chat
  function anotar(...l) {
    linhas.push(l)
    if (linhas.length > 150) linhas.shift()
    const c = q('#linhas')
    if (!c) { if (l[0] === 'f-npc' || l[0] === 'f-fala') q('[data-dock=chat]').classList.add('novo'); return }
    const noFim = c.scrollHeight - c.scrollTop - c.clientHeight < 40
    c.append(linhaChat(l))
    if (noFim) c.scrollTop = c.scrollHeight
  }

  function linhaChat([classe, de, texto]) {
    const p = h('p', { class: classe }, de ? h('b', {}, de + ': ') : null)
    // {palavra} do NPC vira botao: um toque responde
    for (const t of texto.split(/(\{[^}]+\})/)) p.append(t[0] === '{' && classe === 'f-npc' ? h('button', { onclick: () => dizer(t.slice(1, -1)) }, t.slice(1, -1)) : t)
    return p
  }

  function chat() {
    if (q('#chat')) { q('#chat').remove(); return marcar() }
    const p = painel('chat', 'Conversa', '', [fechar(chat)])
    p.corpo.remove()
    const campo = h('input', { placeholder: 'Escreva aqui', maxlength: '250', autocomplete: 'off', enterkeyhint: 'send' })
    const enviar = e => { e.preventDefault(); const t = campo.value.trim(); if (t) dizer(t); campo.value = '' }
    p.append(h('div', { id: 'linhas' }, ...linhas.map(linhaChat)), h('form', { id: 'escrever', onsubmit: enviar }, campo, h('button', { class: 'redondo moldura', html: svg('sobe'), 'aria-label': 'Enviar' })))
    hud.append(p)
    noLugar(p)
    q('#linhas').scrollTop = 1e9
    q('[data-dock=chat]').classList.remove('novo')
    marcar()
  }

  function avisar(t) {
    if (!C.avisos || !t) return
    const a = q('#avisos'), p = h('p', {}, t)
    while (a.children.length > 2) a.firstChild.remove()
    p.onanimationend = () => p.remove()
    a.append(p)
  }

  // ---------------------------------------------------------------- telas cheias
  const tirarTela = n => q('#t-' + n)?.remove()
  function tela(n, titulo, fechou, extra = []) {
    let p = q('#t-' + n)
    if (!p) hud.append(p = painel('t-' + n, titulo, 'tela', []))
    p.querySelector('header').replaceChildren(...extra, p.titulo, fechar(() => { tirarTela(n); fechou() }))
    p.titulo.textContent = titulo
    return p
  }
  const semAcento = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
  const curto = n => n >= 1e9 ? (n / 1e9).toFixed(1).replace('.', ',') + ' bi' : n >= 1e8 ? (n / 1e6).toFixed(0) + ' mi' : num(n)
  const abas = (l, atual, f) => h('div', { class: 'abas' }, ...l.map(([k, n]) => h('button', { class: 'moldura' + (k === atual ? ' ligado' : ''), onclick: () => f(k) }, n)))
  const linhaItem = (id, nome, detalhe, direita, f, apagada) => h('button', { class: 'prod' + (apagada ? ' apagada' : ''), onclick: f }, h('i', { class: 'fig' }, ...(id ? [img([id, 1])] : [])), h('span', {}, nome, h('small', {}, detalhe)), h('b', {}, direita))
  const buscar = (texto, f) => {
    const c = h('input', { class: 'campo', type: 'search', placeholder: 'Procurar', autocomplete: 'off', autocapitalize: 'off', enterkeyhint: 'search' })
    c.value = texto
    c.oninput = () => f(c.value)
    c.onkeydown = e => { if (e.key === 'Enter') c.blur() }
    return c
  }

  // Quantidade: numero digitado, barra e botoes de mais e menos, sempre combinando
  function contador(max, inicio, mudou) {
    let v = Math.min(max, inicio)
    const campo = h('input', { class: 'campo', inputmode: 'numeric', 'aria-label': 'Quantidade' }), barra = h('input', { type: 'range', min: '1', max: String(Math.max(1, max)), 'aria-label': 'Quantidade' })
    const por = (n, digitando) => { v = Math.max(1, Math.min(max, n || 1)); if (!digitando) campo.value = v; barra.value = v; mudou(v) }
    campo.oninput = () => por(+campo.value.replace(/\D/g, ''), true)
    campo.onblur = () => por(v)
    barra.oninput = () => por(+barra.value)
    const b = (t, f) => h('button', { class: 'moldura', type: 'button', onclick: f }, t)
    const e = h('div', { class: 'conta' }, b('−', () => por(v - 1)), campo, b('+', () => por(v + 1)), b('Tudo', () => por(max)), barra)
    setTimeout(() => por(v))
    return e
  }
  function quanto({ titulo, id, max, inicio = 1, resumo, ok, rotulo, extra = [] }) {
    folha(titulo, c => {
      let v = inicio
      const linha = h('p', { class: 'resumo' }), feito = h('button', { class: 'ouro largo', onclick: () => { tirarFolha(); ok(v) } }, rotulo)
      c.append(h('div', { class: 'juntos' }, h('i', { class: 'fig' }, img([id, 1])), linha), contador(max, inicio, n => { v = n; linha.textContent = resumo(n) }), ...extra, feito)
    })
  }

  // ---------------------------------------------------------------- loja do NPC
  const L = { itens: [], tenho: new Map(), ouro: 0, aba: 'c', busca: '', bolsa: false }
  function telaLoja() {
    const p = tela('loja', 'Loja', () => jogo('lojafecha')), tem = k => L.itens.some(i => i[k])
    const l = [...(tem(3) ? [['c', 'Comprar']] : []), ...(tem(4) ? [['v', 'Vender']] : [])]
    p.corpo.replaceChildren(h('p', { class: 'saldo' }), abas(l, L.aba, k => { L.aba = k; telaLoja() }), buscar(L.busca, t => { L.busca = t; listarLoja() }), h('div', { class: 'lista' }))
    listarLoja()
  }
  function listarLoja() {
    const p = q('#t-loja'), compra = L.aba === 'c', b = semAcento(L.busca)
    p.querySelector('.saldo').replaceChildren('Seu dinheiro: ', h('b', {}, num(L.ouro) + ' gp'))
    const l = L.itens.map((i, n) => ({ i, n: n + 1, tem: L.tenho.get(i[0]) || 0 })).filter(({ i }) => i[compra ? 3 : 4] > 0 && semAcento(i[1]).includes(b))
    // Na venda, o que voce tem vem primeiro
    if (!compra) l.sort((a, b) => !!b.tem - !!a.tem)
    p.querySelector('.lista').replaceChildren(...l.map(({ i, n, tem }) => {
      const preco = i[compra ? 3 : 4], da = compra ? L.ouro >= preco : tem > 0
      return linhaItem(i[0], i[1], compra ? i[2].toLocaleString('pt-BR') + ' oz' + (tem ? ` · você tem ${num(tem)}` : '') : tem ? `você tem ${num(tem)}` : 'você não tem', num(preco) + ' gp', () => {
        if (!da) return avisar(compra ? 'Você não tem dinheiro para este item.' : 'Você não tem este item.')
        const peso = compra && i[2] > 0 ? Math.floor(E.vida.cap / i[2]) : 1e9
        const max = Math.min(i[5] ? 10000 : 100, compra ? Math.min(Math.floor(L.ouro / preco), peso) : tem)
        if (max < 1) return avisar('Está pesado demais para você carregar.')
        const ver = h('input', { type: 'checkbox' })
        ver.checked = L.bolsa
        ver.onchange = () => L.bolsa = ver.checked
        quanto({ titulo: i[1], id: i[0], max, inicio: compra ? 1 : max, resumo: q => `${num(q)} por ${num(q * preco)} gp`, rotulo: compra ? 'Comprar' : 'Vender',
          extra: compra ? [h('label', { class: 'marca' }, ver, 'Comprar dentro de backpacks')] : [], ok: q => jogo(compra ? `lojacompra ${n} ${q} ${L.bolsa ? 1 : 0}` : `lojavende ${n} ${q}`) })
      }, !da)
    }))
    if (!l.length) p.querySelector('.lista').append(h('p', { class: 'vazia' }, 'Nada encontrado.'))
  }

  // ---------------------------------------------------------------- stash
  const S = { itens: [], busca: '' }
  function telaStash() {
    const novo = !q('#t-stash')
    if (novo) S.busca = ''
    const p = tela('stash', 'Supply Stash', () => { })
    const listar = () => {
      const l = S.itens.filter(i => semAcento(i[2]).includes(semAcento(S.busca))).sort((a, b) => a[2].localeCompare(b[2]))
      p.querySelector('.lista').replaceChildren(...l.map(([id, n, nome]) => linhaItem(id, nome, 'toque para retirar', num(n), () => quanto({ titulo: nome, id, max: n, resumo: q => `Retirar ${num(q)} de ${num(n)}`, rotulo: 'Retirar', ok: q => jogo(`stashtira ${id} ${q}`) }))))
      if (!l.length) p.querySelector('.lista').append(h('p', { class: 'vazia' }, S.itens.length ? 'Nada encontrado.' : 'O stash está vazio. Para guardar, com o depot aberto, segure o dedo em um item da mochila e toque em "Guardar no stash".'))
    }
    if (novo) p.corpo.replaceChildren(buscar('', t => { S.busca = t; listar() }), h('div', { class: 'lista' }))
    listar()
  }

  // ---------------------------------------------------------------- market
  const M = { catalogo: [], depot: [], ouro: { banco: 0, bolsa: 0 }, aba: 'itens', busca: '', cat: 0, so: false, item: null, ofertas: { compra: [], venda: [] } }
  const CATS = ['Todas as categorias', 'Armors', 'Amulets', 'Boots', 'Containers', 'Decoration', 'Food', 'Helmets and Hats', 'Legs', 'Others', 'Potions', 'Rings', 'Runes', 'Shields', 'Tools', 'Valuables', 'Ammunition', 'Axes', 'Clubs', 'Distance Weapons', 'Swords', 'Wands and Rods', 'Premium Scrolls', 'Tibia Coins', 'Creature Products', 'Quivers', 'Soul Cores', 'Fist Weapons']
  const rico = () => (M.ouro.banco || 0) + (M.ouro.bolsa || 0)
  const noDepot = (id, tier) => M.depot.reduce((s, d) => s + (d[0] === id && d[1] === tier ? d[2] : 0), 0)
  const pedirOfertas = () => jogo(M.item ? `mver 3 ${M.item.id} ${M.item.tier}` : M.aba === 'minhas' ? 'mver 2 0 0' : 'mver 1 0 0')
  const zerarOfertas = () => { M.ofertas = { compra: [], venda: [] } }
  // Depois de negociar, pede a lista nova
  const logo = () => setTimeout(() => q('#t-mercado') && (M.item || M.aba !== 'itens') && pedirOfertas(), 700)

  function telaMercado() {
    const volta = h('button', { class: 'volta', html: svg('sobe'), 'aria-label': 'Voltar', onclick: () => { M.item = null; zerarOfertas(); telaMercado() } })
    const p = tela('mercado', M.item ? M.item.nome : 'Market', () => jogo('mfecha'), M.item ? [volta] : [])
    const saldo = h('p', { class: 'saldo' }, 'Banco e bolsa: ', h('b', {}, curto(rico()) + ' gp'))
    if (M.item) return itemMercado(p, saldo)
    const cab = [saldo, abas([['itens', 'Itens'], ['minhas', 'Minhas ofertas'], ['hist', 'Histórico']], M.aba, k => { M.aba = k; zerarOfertas(); if (k !== 'itens') pedirOfertas(); telaMercado() })]
    if (M.aba !== 'itens') return minhasOfertas(p, cab)
    const cat = h('select', { class: 'campo', 'aria-label': 'Categoria' }, ...CATS.map((n, i) => h('option', { value: i }, n)))
    cat.value = M.cat
    cat.onchange = () => { M.cat = +cat.value; M.tanto = 60; listar() }
    const so = h('button', { class: 'ficha' + (M.so ? ' ligado' : ''), onclick: () => { M.so = !M.so; M.tanto = 60; so.classList.toggle('ligado', M.so); listar() } }, 'Só o que eu tenho')
    const l = h('div', { class: 'lista' })
    M.tanto = 60
    const listar = () => {
      const b = semAcento(M.busca), porId = new Map(M.catalogo.map(i => [i[0], i]))
      let r = M.so ? M.depot.map(([id, tier, n]) => ({ i: porId.get(id), tier, n })).filter(x => x.i) : M.catalogo.map(i => ({ i, tier: 0, n: noDepot(i[0], 0) }))
      r = r.filter(({ i }) => (!M.cat || i[2] === M.cat) && (!b || semAcento(i[1]).includes(b)))
      // Nome que comeca com o que foi digitado vem antes
      if (b) r.sort((x, y) => semAcento(y.i[1]).startsWith(b) - semAcento(x.i[1]).startsWith(b))
      l.replaceChildren(...r.slice(0, M.tanto).map(({ i, tier, n }) => {
        const nome = i[1] + (tier ? ` (tier ${tier})` : '')
        return linhaItem(i[0], nome, CATS[i[2]] || '', n ? num(n) + ' no depot' : '', () => { M.item = { id: i[0], nome, tier, pilha: i[3] }; zerarOfertas(); pedirOfertas(); telaMercado() })
      }))
      if (!r.length) l.append(h('p', { class: 'vazia' }, M.so && !M.depot.length ? 'Seu depot está vazio. Só dá para vender o que está guardado nele.' : 'Nada encontrado.'))
      if (r.length > M.tanto) l.append(h('button', { class: 'largo moldura', onclick: () => { M.tanto += 60; listar() } }, `Mostrar mais (${num(r.length - M.tanto)})`))
    }
    p.corpo.replaceChildren(...cab, buscar(M.busca, t => { M.busca = t; M.tanto = 60; listar() }), h('div', { class: 'juntos' }, cat, so), l)
    listar()
  }

  function itemMercado(p, saldo) {
    const { id, tier, nome } = M.item, tem = noDepot(id, tier), passo = id === 22118 ? 25 : 1
    const lote = (k, titulo, vazio, l) => [h('h3', {}, titulo), ...(l.length ? l.map((o, n) => linhaItem(0, num(o.preco) + ' gp', `${o.minha ? 'sua oferta' : o.nome} · até ${o.quando}`, num(o.n) + ' un.', () => {
      if (o.minha) return avisar('Esta oferta é sua. Para cancelar, vá em Minhas ofertas.')
      const max = Math.floor(Math.min(o.n, k === 2 ? rico() / o.preco : tem) / passo) * passo
      if (max < 1) return avisar(k === 2 ? 'Você não tem dinheiro para esta oferta.' : 'Você precisa ter este item guardado no depot.')
      quanto({ titulo: (k === 2 ? 'Comprar ' : 'Vender ') + nome, id, max, inicio: passo, resumo: q => `${num(q)} por ${num(q * o.preco)} gp`, rotulo: k === 2 ? 'Comprar' : 'Vender', ok: q => { jogo(`maceita ${k} ${n + 1} ${Math.max(passo, Math.floor(q / passo) * passo)}`); logo() } })
    })) : [h('p', { class: 'vazia' }, vazio)])]
    p.corpo.replaceChildren(saldo,
      h('div', { class: 'juntos' }, h('i', { class: 'fig' }, img([id, 1])), h('span', {}, tem ? `Você tem ${num(tem)} no depot` : 'Você não tem este item no depot')),
      h('div', { class: 'juntos' }, h('button', { class: 'ouro', onclick: () => criarOferta(1, tem) }, 'Quero vender'), h('button', { class: 'ouro', onclick: () => criarOferta(0, tem) }, 'Quero comprar')),
      h('div', { class: 'lista' }, ...lote(2, 'À venda', 'Ninguém está vendendo agora.', M.ofertas.venda), ...lote(1, 'Gente querendo comprar', 'Ninguém está procurando agora.', M.ofertas.compra)))
  }

  function criarOferta(acao, tem) {
    const { id, tier, nome, pilha } = M.item
    if (acao && !tem) return avisar('Guarde este item no depot para poder vender.')
    const passo = id === 22118 ? 25 : 1, max = Math.min(pilha ? 64000 : 2000, acao ? tem : 1e9)
    folha((acao ? 'Vender ' : 'Comprar ') + nome, c => {
      let n = passo
      const preco = h('input', { class: 'campo', inputmode: 'numeric', placeholder: 'Preço de cada um, em gp' }), conta = h('p', { class: 'resumo' }), anon = h('input', { type: 'checkbox' })
      const valor = () => Math.min(999999999, +preco.value.replace(/\D/g, '') || 0), taxa = () => Math.min(1e6, Math.max(20, Math.ceil(valor() / 50 * n)))
      const ver = () => { conta.textContent = !valor() ? 'Diga a quantidade e o preço.' : acao ? `${num(n)} un. por ${num(valor() * n)} gp. Taxa do market: ${num(taxa())} gp` : `Total ${num(valor() * n + taxa())} gp, já com a taxa de ${num(taxa())} gp` }
      preco.oninput = ver
      c.append(contador(max, passo, v => { n = Math.max(passo, Math.floor(v / passo) * passo); ver() }), preco, h('label', { class: 'marca' }, anon, 'Não mostrar meu nome'), conta,
        h('button', { class: 'ouro largo', onclick: () => {
          if (!valor()) return preco.focus()
          if (rico() < (acao ? taxa() : valor() * n + taxa())) return avisar('Você não tem dinheiro suficiente.')
          tirarFolha(); jogo(`mcria ${acao} ${id} ${tier} ${n} ${valor()} ${anon.checked ? 1 : 0}`); logo()
        } }, 'Criar oferta'))
    })
  }

  function minhasOfertas(p, cab) {
    const hist = M.aba === 'hist', estados = { 0: 'ativa', 1: 'cancelada', 2: 'expirou', 3: 'concluída', 255: 'concluída' }
    const lote = (k, titulo, l) => l.length ? [h('h3', {}, titulo), ...l.map((o, n) => linhaItem(o.id, o.item || 'Item', `${num(o.n)} un. a ${num(o.preco)} gp · ${hist ? estados[o.estado] || '' : 'até ' + o.quando}`, hist ? o.quando : 'Cancelar', () => {
      if (hist) return
      folha('Cancelar esta oferta?', c => c.append(h('p', { class: 'vazia' }, 'O item ou o dinheiro volta para você. A taxa não volta.'), h('button', { class: 'ouro largo', onclick: () => { tirarFolha(); jogo(`mcancela ${k} ${n + 1}`); logo() } }, 'Cancelar oferta')))
    }))] : []
    const l = [...lote(2, 'Vendendo', M.ofertas.venda), ...lote(1, 'Comprando', M.ofertas.compra)]
    p.corpo.replaceChildren(...cab, h('div', { class: 'lista' }, ...(l.length ? l : [h('p', { class: 'vazia' }, hist ? 'Nenhuma negociação ainda.' : 'Você não tem ofertas no market.')])))
  }

  // ---------------------------------------------------------------- conversa com NPC
  // Botoes com as palavras que aquele NPC entende; o que ele disser entre chaves vira botao tambem
  let npc = null, PALAVRAS = {}, calado = 0, esperaOi = 0
  const ROTULOS = { trade: 'Loja', mission: 'Missão', quest: 'Quest', task: 'Task', report: 'Dar notícia', addon: 'Addon', outfit: 'Outfit', promotion: 'Promotion', spells: 'Magias', heal: 'Curar', blessings: 'Blessings', blessing: 'Blessing', job: 'O que você faz?', help: 'Ajuda',
    'deposit all': 'Depositar tudo', balance: 'Ver saldo', 'change gold': 'Trocar moedas', sail: 'Viajar', passage: 'Viajar' }
  const dizer = t => { if (!npc && /^(hi|hello)$/i.test(t)) return cumprimentar(); jogo((npc ? 'falanpc ' : 'fala ') + t); if (npc) { npc.falas.push(['f-fala', 'Você', t]); npc.novas = []; npc.pergunta = false; telaNpc() } }
  const despedir = () => { calado = Date.now() + 2500; jogo('falanpc bye'); fecharNpc() }
  // Quem saiu do jogo no meio da conversa deixa o NPC preso: sem resposta, despede e cumprimenta de novo
  function cumprimentar() {
    jogo('fala hi')
    clearTimeout(esperaOi)
    esperaOi = setTimeout(() => { if (!npc) { calado = Date.now() + 900; jogo('falanpc bye'); setTimeout(() => jogo('fala hi'), 1200) } }, 1800)
  }
  function fecharNpc() { npc = null; tirarTela('npc') }
  function ouvirNpc(nome, texto) {
    if (!npc && Date.now() < calado) return
    // Ficou para tras (viagem de barco, por exemplo): nao abre conversa com quem nao esta mais aqui
    if (!E.perto.some(b => b.nome === nome)) return fecharNpc()
    if (!npc || npc.nome !== nome) npc = { nome, falas: [], novas: [] }
    npc.falas.push(['f-npc', '', texto])
    npc.falas = npc.falas.slice(-12)
    npc.novas.push(...[...texto.matchAll(/\{([^}]+)\}/g)].map(m => m[1].toLowerCase()))
    const fim = texto.trim().split(/[.!?]\s+/).pop()
    npc.pergunta = /\?$/.test(fim) && !/\b(what|how|who|where|which|when|why)\b/i.test(fim)
    telaNpc()
  }
  function telaNpc() {
    const s = PALAVRAS[npc.nome] || {}
    q('#chat')?.remove()
    const p = tela('npc', npc.nome, despedir)
    const ficha = (palavra, classe = '', rotulo = ROTULOS[palavra]) => h('button', { class: 'ficha ' + classe, onclick: () => dizer(palavra) }, rotulo || palavra, rotulo && semAcento(rotulo) !== palavra ? h('small', {}, palavra) : null)
    const valor = (t, palavra) => h('button', { class: 'ficha', onclick: () => pedirValor(t, palavra) }, t, h('small', {}, palavra + '...'))
    const padrao = [...(s.l ? ['trade'] : []), ...(s.b ? ['deposit all', 'balance', 'change gold'] : []), ...(s.k || [])]
    const novas = [...new Set(npc.novas)].filter(w => !padrao.includes(w) && !['yes', 'no', 'bye'].includes(w) && !(s.b && ['deposit', 'withdraw'].includes(w)))
    const simNao = [h('button', { class: 'ficha' + (npc.pergunta ? ' sim' : ''), onclick: () => dizer('yes') }, 'Sim', h('small', {}, 'yes')), h('button', { class: 'ficha' + (npc.pergunta ? ' nao' : ''), onclick: () => dizer('no') }, 'Não', h('small', {}, 'no'))]
    const fichas = [...novas.map(w => ficha(w, 'nova')), ...padrao.map(w => ficha(w)), ...(s.b ? [valor('Depositar', 'deposit'), valor('Sacar', 'withdraw')] : []),
      ...(s.v || []).filter(v => !novas.includes(v)).map(v => ficha(v, '', v.replace(/(^|\s)\S/g, c => c.toUpperCase())))]
    // Se ele perguntou algo, sim e nao vem primeiro
    npc.pergunta ? fichas.unshift(...simNao) : fichas.push(...simNao)
    const falas = h('div', { class: 'falas' }, ...npc.falas.map(linhaChat))
    p.corpo.replaceChildren(falas, h('div', { class: 'fichas' }, ...fichas, h('button', { class: 'ficha', onclick: escrever }, 'Escrever...'), h('button', { class: 'ficha', onclick: despedir }, 'Tchau', h('small', {}, 'bye'))))
    falas.scrollTop = 1e9
    marcar()
  }
  function escrever() {
    folha('Falar com ' + npc.nome, c => {
      const campo = h('input', { class: 'campo', maxlength: '200', autocomplete: 'off', autocapitalize: 'off', enterkeyhint: 'send' })
      c.append(h('form', { class: 'juntos', onsubmit: e => { e.preventDefault(); const t = campo.value.trim(); tirarFolha(); if (t) dizer(t) } }, campo, h('button', { class: 'ouro' }, 'Falar')))
      campo.focus()
    })
  }
  function pedirValor(titulo, palavra) {
    folha(titulo + ' quanto?', c => {
      const campo = h('input', { class: 'campo', inputmode: 'numeric', placeholder: 'Valor em gp' })
      const vai = v => { tirarFolha(); if (v > 0) dizer(palavra + ' ' + v) }
      c.append(h('form', { class: 'juntos', onsubmit: e => { e.preventDefault(); vai(+campo.value.replace(/\D/g, '')) } }, campo, h('button', { class: 'ouro' }, titulo)),
        h('div', { class: 'fichas' }, ...[100, 1000, 10000, 100000].map(v => h('button', { class: 'ficha', onclick: () => vai(v) }, num(v)))))
    })
  }

  // ---------------------------------------------------------------- minimapa
  // Superficie: imagens prontas do PC (1 ponto = 1 quadrado). Caverna: o que o jogador ja viu, guardado neste aparelho
  const Mi = { onde: null, cam: null, pontos: [], blocos: new Map(), vistos: new Map(), lugares: [], banco: null, quadro: 0 }
  const LADO = 64, ZOOM = [1, 2, 3, 4, 6]
  const pintar = () => { if (!Mi.quadro && C.mini) Mi.quadro = requestAnimationFrame(desenharMini) }

  function blocoMapa(x, y, z) {
    const k = `${x}-${y}-${z}`
    if (!Mi.blocos.has(k)) {
      const i = new Image()
      i.onload = pintar
      i.src = `/mapa/${k}.png`
      Mi.blocos.set(k, i)
    }
    const i = Mi.blocos.get(k)
    return i.complete && i.naturalWidth ? i : null
  }

  function abrirBanco() {
    const r = indexedDB.open('kaleria-mapa', 1)
    r.onupgradeneeded = () => r.result.createObjectStore('vistos')
    r.onsuccess = () => { Mi.banco = r.result; Mi.vistos.forEach(lerVisto); pintar() }
  }
  function lerVisto(v) {
    if (!Mi.banco) return
    const r = Mi.banco.transaction('vistos').objectStore('vistos').get(v.k)
    r.onsuccess = () => {
      if (!r.result) return
      r.result.forEach((c, i) => { if (c && !v.cores[i]) pintarVisto(v, i, c) })
      pintar()
    }
  }
  function visto(x, y, z) {
    const k = `${z}:${x}:${y}`
    let v = Mi.vistos.get(k)
    if (!v) {
      const tela = h('canvas', { width: LADO, height: LADO })
      Mi.vistos.set(k, v = { k, tela, ctx: tela.getContext('2d'), cores: new Uint8Array(LADO * LADO) })
      lerVisto(v)
    }
    return v
  }
  function pintarVisto(v, i, c) {
    v.cores[i] = c
    v.ctx.fillStyle = `rgb(${(c / 36 | 0) % 6 * 51},${(c / 6 | 0) % 6 * 51},${c % 6 * 51})`
    v.ctx.fillRect(i % LADO, i / LADO | 0, 1, 1)
  }
  let guardandoMapa = 0
  const sujos = new Set()
  function verCaverna([x0, y0, z, larg, t]) {
    for (let n = 0; n * 2 < t.length; n++) {
      const c = parseInt(t.substr(n * 2, 2), 16)
      if (!c) continue
      const x = x0 + n % larg, y = y0 + (n / larg | 0), v = visto(Math.floor(x / LADO), Math.floor(y / LADO), z), i = y % LADO * LADO + x % LADO
      if (v.cores[i] !== c) { pintarVisto(v, i, c); sujos.add(v) }
    }
    clearTimeout(guardandoMapa)
    if (sujos.size) guardandoMapa = setTimeout(() => {
      if (!Mi.banco) return
      const s = Mi.banco.transaction('vistos', 'readwrite').objectStore('vistos')
      sujos.forEach(v => s.put(v.cores, v.k))
      sujos.clear()
    }, 2000)
    pintar()
  }

  function desenharMini() {
    Mi.quadro = 0
    const t = q('#mini canvas')
    if (!t || !Mi.onde || !C.mini) return
    const l = t.clientWidth, k = Math.min(3, devicePixelRatio || 1)
    if (!l) return
    if (t.width !== Math.round(l * k)) t.width = t.height = Math.round(l * k)
    const [px, py, z] = Mi.onde
    // A camera desliza ate o jogador; em escada, barco e templo ela pula
    if (!Mi.cam || Mi.cam[2] !== z || Math.hypot(px - Mi.cam[0], py - Mi.cam[1]) > 12) Mi.cam = [px, py, z]
    else {
      const dx = px - Mi.cam[0], dy = py - Mi.cam[1]
      if (Math.hypot(dx, dy) > .02) { Mi.cam[0] += dx * .16; Mi.cam[1] += dy * .16; pintar() } else { Mi.cam[0] = px; Mi.cam[1] = py }
    }
    const g = t.getContext('2d'), s = ZOOM[C.zoom], meio = l / 2
    const sx = x => (x - Mi.cam[0] - .5) * s + meio, sy = y => (y - Mi.cam[1] - .5) * s + meio
    g.setTransform(k, 0, 0, k, 0, 0)
    g.imageSmoothingEnabled = false
    g.fillStyle = '#0a1026'
    g.fillRect(0, 0, l, l)
    const r = meio / s + 1, x0 = Mi.cam[0] - r, x1 = Mi.cam[0] + r, y0 = Mi.cam[1] - r, y1 = Mi.cam[1] + r
    const por = (im, x, y, n) => g.drawImage(im, Math.round(sx(x) * k) / k, Math.round(sy(y) * k) / k, n * s, n * s)
    if (z < 8) {
      const bx = v => Math.floor((v / 32 - 996) / 16), by = v => Math.floor((v / 32 - 968) / 16)
      for (let x = Math.max(0, bx(x0)); x <= bx(x1); x++) for (let y = Math.max(0, by(y0)); y <= by(y1); y++) {
        const b = blocoMapa(996 + x * 16, 968 + y * 16, z)
        if (b) por(b, (996 + x * 16) * 32, (968 + y * 16) * 32, 512)
      }
    } else for (let x = Math.floor(x0 / LADO); x <= Math.floor(x1 / LADO); x++) for (let y = Math.floor(y0 / LADO); y <= Math.floor(y1 / LADO); y++) por(visto(x, y, z).tela, x * LADO, y * LADO, LADO)
    const bola = (x, y, raio, cor) => { g.beginPath(); g.arc(sx(x + .5), sy(y + .5), raio, 0, 7); g.fillStyle = cor; g.fill(); g.lineWidth = 1; g.strokeStyle = '#000'; g.stroke() }
    // NPCs: banco, loja e viagem com simbolo; os outros so um ponto
    for (const [, x, y, lz, tipo] of Mi.lugares) {
      if (lz !== z || x < x0 || x > x1 || y < y0 || y > y1) continue
      if (!tipo || s < 2) { bola(x, y, 1.8, '#8fdc7a'); continue }
      bola(x, y, 5.5, { b: '#f0c469', l: '#8fdc7a', v: '#7fc8f5' }[tipo])
      const a = sx(x + .5), b = sy(y + .5)
      g.strokeStyle = g.fillStyle = '#10182f'
      g.lineWidth = 1.3
      g.beginPath()
      if (tipo === 'b') { g.font = '800 8.5px system-ui'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('$', a, b + .6) }
      else if (tipo === 'l') { g.rect(a - 2.5, b - 1, 5, 3.6); g.fill(); g.beginPath(); g.arc(a, b - 1, 1.6, Math.PI, 0); g.stroke() }
      else { g.moveTo(a - 3.2, b + .8); g.lineTo(a + 3.2, b + .8); g.lineTo(a + 1.8, b + 3); g.lineTo(a - 1.8, b + 3); g.fill(); g.beginPath(); g.moveTo(a, b + .5); g.lineTo(a, b - 3.4); g.lineTo(a + 2.6, b - .6); g.stroke() }
    }
    for (const [x, y, tipo] of Mi.pontos) if (tipo !== 'n') bola(x, y, 2.6, tipo === 'm' ? '#ff4d3a' : '#5fb0ff')
    bola(px, py, 3.6, '#fff')
    g.beginPath(); g.arc(sx(px + .5), sy(py + .5), 6.2, 0, 7); g.lineWidth = 1.4; g.strokeStyle = '#f0c469'; g.stroke()
  }

  function minimapa() {
    const b = (t, n, f) => h('button', { class: 'moldura', 'aria-label': n, onclick: f }, t)
    const zoom = d => () => { C.zoom = Math.max(0, Math.min(ZOOM.length - 1, C.zoom + d)); salvar(); pintar() }
    const p = h('section', { id: 'mini', class: 'moldura', 'aria-label': 'Mini mapa' }, h('canvas'), h('div', {}, b('−', 'Afastar', zoom(-1)), b('+', 'Aproximar', zoom(1))))
    // Arrastar leva o mapa; toque curto manda o personagem andar ate la
    p.addEventListener('pointerdown', e => {
      if (e.button || e.target.closest('button') || hud.classList.contains('arrumar')) return
      e.stopPropagation()
      const c = p.getBoundingClientRect(), dx = e.clientX - c.left, dy = e.clientY - c.top
      let andou = false
      prender(p, e)
      p.onpointermove = m => {
        if (!andou && Math.hypot(m.clientX - e.clientX, m.clientY - e.clientY) < 9) return
        if (!andou) { andou = true; tremer(8); p.classList.remove('pousa'); p.classList.add('voando') }
        colocar(p, m.clientX - dx, m.clientY - dy)
      }
      p.onpointerup = p.onpointercancel = m => {
        p.onpointermove = p.onpointerup = p.onpointercancel = null
        p.classList.remove('voando')
        if (!andou) {
          const s = ZOOM[C.zoom]
          if (m.type === 'pointerup' && Mi.cam) jogo(`vai ${Math.round(Mi.cam[0] + (dx - c.width / 2) / s)} ${Math.round(Mi.cam[1] + (dy - c.height / 2) / s)} ${Mi.cam[2]}`)
          return
        }
        // Perto da borda ele encosta sozinho, com a mesma folga das outras pecas
        const perto = (v, t, max) => v < 30 ? 8 : v > max - t - 30 ? max - t - 8 : v
        const x = perto(p.offsetLeft, p.offsetWidth, innerWidth), y = perto(p.offsetTop, p.offsetHeight, innerHeight)
        p.classList.add('pousa')
        colocar(p, x, y)
        C.pos[lado() + 'mini'] = [x, y]
        salvar()
        aplicar()
      }
    })
    return p
  }

  // ---------------------------------------------------------------- automacao
  // As regras rodam no jogo (hud.lua); aqui a pessoa escolhe e ve o que esta acontecendo
  const POCOES = [[7876, 'Small Health Potion', 'hp'], [266, 'Health Potion', 'hp'], [236, 'Strong Health Potion', 'hp'], [239, 'Great Health Potion', 'hp'], [7643, 'Ultimate Health Potion', 'hp'], [23375, 'Supreme Health Potion', 'hp'],
    [268, 'Mana Potion', 'mp'], [237, 'Strong Mana Potion', 'mp'], [238, 'Great Mana Potion', 'mp'], [23373, 'Ultimate Mana Potion', 'mp'], [7642, 'Great Spirit Potion', 'hp'], [23374, 'Ultimate Spirit Potion', 'hp'],
    [3152, 'Intense Healing Rune', 'hp'], [3160, 'Ultimate Healing Rune', 'hp']]
  const RUNAS = [[3174, 'Light Magic Missile'], [3198, 'Heavy Magic Missile'], [3179, 'Stalagmite'], [3158, 'Icicle'], [3189, 'Fireball'], [3155, 'Sudden Death'], [3161, 'Avalanche'], [3191, 'Great Fireball'], [3202, 'Thunderstorm'], [3175, 'Stone Shower'], [3200, 'Explosion']]
  const LINHAS = [['Ficar vivo', [['cura', 'Cura com magia'], ['mana', 'Mana'], ['pot1', 'Poção 1'], ['pot2', 'Poção 2']]], ['Atacar', [['atk', 'Ataque automático'], ['mag1', 'Magia 1'], ['mag2', 'Magia 2'], ['runa1', 'Runa 1'], ['runa2', 'Runa 2']]]]
  const NOMEITEM = new Map([...POCOES, ...RUNAS])
  let restam = {}, tenho = {}, aoContar = null
  const ehCura = m => lista(m.g).includes(2) && !/Wound|Poison|Burn|Curse|Bleed|Electr|Mass|Party|Friend|Sio/i.test(m.n)
  const ehAtaque = m => lista(m.g).includes(1)

  function criarAuto() {
    const magia = () => ({ on: false, m: null, n: 1, d: 3, esp: 0 }), runa = () => ({ on: false, id: null, n: 1, esp: 0 })
    C.auto = { on: false, atk: { on: true, quem: 'perto', alcance: 5, seguir: true }, cura: { on: true, m: null, p: 70, esp: 0 }, mana: { on: true, id: 268, de: 'mp', p: 50, esp: 0 },
      pot1: { on: false, id: 266, de: 'hp', p: 50, esp: 0 }, pot2: { on: false, id: 236, de: 'hp', p: 30, esp: 0 }, mag1: magia(), mag2: magia(), runa1: runa(), runa2: runa() }
  }
  function mandarAuto() {
    if (!C.auto) return
    const a = structuredClone(C.auto)
    for (const k of ['cura', 'mag1', 'mag2']) if (a[k].m) a[k].m.g = lista(a[k].m.g); else delete a[k].m
    for (const k of ['runa1', 'runa2']) if (!a[k].id) delete a[k].id
    jogo('auto ' + JSON.stringify(a))
    for (const c of ['ligado', 'vivo']) q('[data-dock=auto]').classList.toggle(c, C.auto.on)
  }
  const mudarAuto = () => { salvar(); mandarAuto(); telaAuto() }
  function ligarAuto(v) {
    C.auto.on = v
    salvar(); mandarAuto(); tremer(14)
    avisar(v ? 'Automação ligada.' : 'Automação desligada.')
    if (q('#t-auto')) telaAuto()
  }

  function resumoAuto(k) {
    const l = C.auto[k], junto = (...t) => t.filter(Boolean).join(' · '), espera = l.esp ? `a cada ${l.esp} s` : ''
    if (k === 'atk') return junto(l.quem === 'fraco' ? 'o mais fraco' : 'o mais perto', `até ${l.alcance} quadrados`, l.seguir && 'segue o monstro')
    if (k === 'cura') return l.m ? junto(l.m.n, `vida em ${l.p}% ou menos`) : 'Toque para escolher a magia'
    if (l.de) return junto(NOMEITEM.get(l.id), `${l.de === 'hp' ? 'vida' : 'mana'} em ${l.p}% ou menos`, espera)
    const n = l.n > 1 ? `com ${l.n} ou mais monstros` : ''
    if (k.startsWith('mag')) return l.m ? junto(l.m.n, ehAtaque(l.m) && n, espera) : 'Toque para escolher a magia'
    return l.id ? junto(NOMEITEM.get(l.id), n, espera) : 'Toque para escolher a runa'
  }
  const vazioAuto = l => 'm' in l ? !l.m : 'id' in l ? !l.id : false

  function telaAuto() {
    const p = tela('auto', 'Automação', () => { }), rolagem = p.querySelector('.lista')?.scrollTop || 0, a = C.auto
    const linha = ([k, nome]) => {
      const l = a[k], fig = h('i', { class: 'fig', 'data-k': k })
      if (l.m) fig.append(iconeMagia(l.m.i, 38)); else if (l.id) fig.append(img([l.id, 1]), h('span', { class: 'qt' })); else fig.innerHTML = svg(k === 'atk' ? 'espadas' : 'mais')
      return h('div', { class: 'regra' + (l.on ? ' on' : '') }, h('button', { class: 'abre', onclick: () => ajustarAuto(k, nome) }, fig, h('span', {}, nome, h('small', {}, resumoAuto(k)))),
        h('button', { class: 'chave', role: 'switch', 'aria-checked': String(l.on), 'aria-label': nome, onclick: () => { if (!l.on && vazioAuto(l)) return ajustarAuto(k, nome); l.on = !l.on; mudarAuto() } }))
    }
    p.corpo.replaceChildren(h('button', { class: 'mestre' + (a.on ? ' on' : ''), onclick: () => ligarAuto(!a.on) }, h('i', { html: svg('auto') }), h('span', {}, a.on ? 'Ligada' : 'Desligada', h('small', {}, a.on ? 'Toque para parar tudo' : 'Toque para começar'))),
      h('div', { class: 'lista' }, ...LINHAS.flatMap(([t, l]) => [h('h3', {}, t), ...l.map(linha)]), h('p', { class: 'vazia' }, 'Segure o dedo no botão do robô para ligar e desligar sem abrir esta tela.')))
    p.querySelector('.lista').scrollTop = rolagem
    contarAuto()
    girarAuto()
  }
  function contarAuto() {
    for (const f of hud.querySelectorAll('#t-auto [data-k]')) {
      const s = f.querySelector('.qt'), n = restam[f.dataset.k] || 0
      if (s) { s.textContent = n ? curto(n) : 'acabou'; f.classList.toggle('acabou', !n) }
    }
  }
  // Relogio de espera em cima do icone de cada regra
  let girandoAuto = false
  function girarAuto() {
    const agora = performance.now()
    let vivo = false
    for (const f of hud.querySelectorAll('#t-auto [data-k]')) {
      const l = C.auto[f.dataset.k]
      let w = null, o = f.querySelector('em')
      for (const k of ['k' + f.dataset.k, ...(l.m ? ['m' + l.m.id, ...lista(l.m.g).map(g => 'g' + g)] : [])]) { const x = esperas.get(k); if (x && x.fim > agora && (!w || x.fim > w.fim)) w = x }
      if (!w) { o?.remove(); continue }
      vivo = true
      if (!o) f.append(o = h('em'))
      o.style.setProperty('--p', (w.fim - agora) / w.ms * 100 + '%')
    }
    if (vivo && !girandoAuto) { girandoAuto = true; requestAnimationFrame(() => { girandoAuto = false; girarAuto() }) }
  }

  function ajustarAuto(k, nome, escolhendo = vazioAuto(C.auto[k])) {
    const l = C.auto[k], refazer = () => { mudarAuto(); ajustarAuto(k, nome, false) }, rolagem = q('#folha .corpo')?.scrollTop || 0
    folha(nome, c => {
      if (escolhendo) {
        const pronto = () => { l.on = true; refazer() }
        if ('m' in l) {
          const ms = magias.filter(m => k === 'cura' ? ehCura(m) : !lista(m.g).includes(2))
          if (!ms.length) return c.append(h('p', { class: 'vazia' }, 'Você ainda não tem magias deste tipo neste nível.'))
          return c.append(...ms.map(m => h('button', { class: 'magia', onclick: () => {
            l.m = m
            // Magia de apoio (haste, escudo) nao precisa de monstro; so nao pode repetir toda hora
            if (k !== 'cura') { l.esp = ehAtaque(m) ? 0 : 20; l.d = m.r > 0 ? Math.min(7, m.r) : [4, 8].includes(E.vida.voc) || /^exori( gran| mas)?$/.test(m.f) ? 1 : 3 }
            pronto()
          } }, iconeMagia(m.i, 36), h('span', {}, m.n, h('small', {}, m.f)), h('em', {}, m.mp + ' mana'))))
        }
        jogo('tenho ' + (l.de ? POCOES : RUNAS).map(i => i[0]).join(' '))
        aoContar = () => { if (c.isConnected && c.childNodes.length) { aoContar = null; ajustarAuto(k, nome, true) } }
        const itens = (l.de ? POCOES : RUNAS).map(i => ({ id: i[0], n: i[1], de: i[2], tem: tenho['i' + i[0]] || 0 })).sort((a, b) => !!b.tem - !!a.tem)
        return c.append(...itens.map(i => linhaItem(i.id, i.n, i.tem ? `na mochila: ${num(i.tem)}` : 'você não tem', '', () => { l.id = i.id; if (i.de && k !== 'mana') l.de = i.de; pronto() })))
      }
      const fila = (t, ...e) => h('div', { class: 'ajuste' }, h('span', {}, t), ...e)
      const opcs = (t, campo, ops) => fila(t, h('div', { class: 'opcs' }, ...ops.map(([v, n]) => h('button', { class: l[campo] === v ? 'ligado' : '', onclick: () => { l[campo] = v; refazer() } }, n))))
      const barra = (t, campo, min, max, passo, diz) => {
        const v = h('b', {}, diz(l[campo])), b = h('input', { type: 'range', min, max, step: passo, 'aria-label': t })
        b.value = l[campo]
        b.oninput = () => { l[campo] = +b.value; v.textContent = diz(l[campo]) }
        b.onchange = mudarAuto
        return h('div', { class: 'ajuste regua' }, h('span', {}, t), v, b)
      }
      const quadrados = v => v + (v > 1 ? ' quadrados' : ' quadrado')
      if (l.m) c.append(h('button', { class: 'magia escolhida', onclick: () => ajustarAuto(k, nome, true) }, iconeMagia(l.m.i, 36), h('span', {}, l.m.n, h('small', {}, l.m.f)), h('em', {}, 'trocar')))
      if (l.id) c.append(h('button', { class: 'magia escolhida', onclick: () => ajustarAuto(k, nome, true) }, h('i', { class: 'fig' }, img([l.id, 1])), h('span', {}, NOMEITEM.get(l.id)), h('em', {}, 'trocar')))
      if (k === 'atk') {
        const s = h('button', { class: 'chave', role: 'switch', 'aria-checked': String(l.seguir), 'aria-label': 'Seguir o monstro', onclick: () => { l.seguir = !l.seguir; refazer() } })
        c.append(opcs('Atacar primeiro', 'quem', [['perto', 'O mais perto'], ['fraco', 'O mais fraco']]), barra('Distância', 'alcance', 1, 7, 1, quadrados), h('div', { class: 'linha' }, 'Seguir o monstro', s))
      }
      if (k.startsWith('pot')) c.append(opcs('Olhar para', 'de', [['hp', 'Vida'], ['mp', 'Mana']]))
      if ('p' in l) c.append(barra(`Usar com ${k === 'cura' || l.de === 'hp' ? 'vida' : 'mana'} em`, 'p', 5, 95, 5, v => v + '% ou menos'))
      const ataca = k.startsWith('runa') || k.startsWith('mag') && ehAtaque(l.m)
      if (ataca) c.append(opcs('Mínimo de monstros juntos', 'n', [1, 2, 3, 4, 5].map(v => [v, String(v)])))
      if (ataca && l.m) c.append(barra('Distância do alvo', 'd', 1, 7, 1, quadrados))
      if ('esp' in l && k !== 'cura') c.append(opcs('Esperar entre um uso e outro', 'esp', [[0, 'Não'], [3, '3 s'], [5, '5 s'], [10, '10 s'], [20, '20 s'], [60, '60 s']]))
      c.append(h('button', { class: 'ouro largo', onclick: tirarFolha }, 'Pronto'))
    })
    const c = q('#folha .corpo')
    if (c && !escolhendo) c.scrollTop = rolagem
  }

  // ---------------------------------------------------------------- loot
  // O servidor guarda qual mochila recebe cada tipo; a lista de pular ou coletar fica neste aparelho e vai para ele ao entrar
  const TIPOS = [[31, 'Todo o resto', 2853], [30, 'Dinheiro', 3031], [24, 'Creature products', 5877], [15, 'Valiosos', 3028], [10, 'Poções', 266], [12, 'Runas', 3155], [6, 'Comida', 3577], [1, 'Armaduras', 3357], [7, 'Elmos', 3351], [8, 'Calças', 3557], [3, 'Botas', 3552], [13, 'Escudos', 3425], [2, 'Amuletos', 3081], [11, 'Anéis', 3051],
    [17, 'Machados', 3269], [18, 'Clavas', 3270], [20, 'Espadas', 3264], [19, 'Armas de distância', 3350], [21, 'Wands e rods', 3074], [16, 'Munição', 3447], [14, 'Ferramentas', 3457], [4, 'Mochilas e bolsas', 2854], [5, 'Decoração', 2811], [9, 'Outros', 3031]]
  const Lo = { aba: 'que', busca: '', onde: {}, principal: true, malas: [] }
  const filtro = () => C.loot ??= { modo: 'pular', pular: [], pegar: [] }
  const mandarFiltro = () => { const f = filtro(); jogo(`filtro ${f.modo === 'pegar' ? 1 : 0} ` + f[f.modo].map(i => i[0]).join(' ')) }
  const naLista = (k, id) => filtro()[k].some(i => i[0] === id)
  function mudarLista(k, id, nome) {
    const f = filtro()
    f[k] = naLista(k, id) ? f[k].filter(i => i[0] !== id) : [...f[k], [id, nome]]
    salvar()
    mandarFiltro()
  }

  function telaLoot() {
    const p = tela('loot', 'Loot', () => { }), f = filtro(), rolagem = p.querySelector('.lista')?.scrollTop || 0
    const cab = abas([['que', 'O que pegar'], ['onde', 'Onde guardar']], Lo.aba, k => { Lo.aba = k; if (k === 'onde') jogo('mochilas'); telaLoot() })
    if (Lo.aba === 'onde') {
      p.corpo.replaceChildren(cab, h('div', { class: 'linha' }, 'Sem mochila escolhida, usar a principal', h('button', { class: 'chave', role: 'switch', 'aria-checked': String(Lo.principal), 'aria-label': 'Usar a mochila principal', onclick: () => jogo('lootprincipal ' + (Lo.principal ? 0 : 1)) })),
        h('div', { class: 'lista' }, ...TIPOS.map(([t, n, icone]) => {
          const id = Lo.onde[t]
          const b = linhaItem(icone, n, id ? 'vai para esta mochila' : t === 31 ? 'mochila principal' : 'igual a "Todo o resto"', '', () => escolherMochila(t, n))
          b.lastChild.append(...(id ? [h('i', { class: 'fig' }, img([id, 1]))] : ['escolher']))
          return b
        })))
      p.querySelector('.lista').scrollTop = rolagem
      return
    }
    const k = f.modo, l = h('div', { class: 'lista' })
    const listar = () => {
      const b = semAcento(Lo.busca), minha = f[k]
      // Sem busca: a lista da pessoa e o que esta nas mochilas abertas. Com busca: todos os itens
      const nomes = new Map(M.catalogo.map(i => [i[0], i[1]]))
      const todos = [[3031, 'gold coin'], [3035, 'platinum coin'], ...M.catalogo]
      const perto = [...new Set(possuidos().map(i => i[0]))].filter(id => nomes.has(id) && !naLista(k, id)).map(id => [id, nomes.get(id)])
      const linha = ([id, n]) => {
        const tem = naLista(k, id)
        const e = linhaItem(id, n, tem ? k === 'pular' ? 'fica no corpo' : 'vai para a mochila' : '', tem ? 'tirar' : k === 'pular' ? 'pular' : 'coletar', () => { mudarLista(k, id, n); const r = l.scrollTop; listar(); l.scrollTop = r })
        if (tem) e.classList.add('marcada')
        return e
      }
      if (b) {
        const r = todos.filter(i => semAcento(i[1]).includes(b)).sort((x, y) => semAcento(y[1]).startsWith(b) - semAcento(x[1]).startsWith(b)).slice(0, 60)
        return l.replaceChildren(...(r.length ? r.map(linha) : [h('p', { class: 'vazia' }, 'Nada encontrado.')]))
      }
      l.replaceChildren(h('h3', {}, k === 'pular' ? 'Deixar no corpo' : 'Pegar do corpo'), ...(minha.length ? minha.map(linha) : [h('p', { class: 'vazia' }, k === 'pular' ? 'Nada na lista: você pega tudo. Procure um item acima para deixar ele no corpo.' : 'Nada na lista: assim você não pega nada. Procure os itens que você quer pegar.')]),
        ...(perto.length ? [h('h3', {}, 'Nas suas mochilas abertas'), ...perto.map(linha)] : []))
    }
    const modo = h('div', { class: 'opcs' }, ...[['pular', 'Tudo, menos a lista'], ['pegar', 'Só o que está na lista']].map(([v, n]) => h('button', { class: k === v ? 'ligado' : '', onclick: () => { f.modo = v; salvar(); mandarFiltro(); telaLoot() } }, n)))
    p.corpo.replaceChildren(cab, h('div', { class: 'ajuste modo' }, modo), buscar(Lo.busca, t => { Lo.busca = t; listar() }), l)
    listar()
    l.scrollTop = rolagem
  }
  function abrirLoot() { Lo.busca = ''; jogo('catalogo'); jogo('mochilas'); telaLoot() }

  function escolherMochila(t, nome) {
    folha(nome, c => {
      c.append(h('p', { class: 'vazia' }, 'Em qual mochila guardar? Se ela não aparecer, abra a mochila onde ela está.'),
        ...Lo.malas.map(m => linhaItem(m.id, m.nome, m.ref[0] === 'e' ? 'equipada' : 'dentro de ' + m.em, Lo.onde[t] === m.id ? 'atual' : '', () => { tirarFolha(); jogo(`loot ${t} ${m.ref}`) })))
      if (Lo.onde[t]) c.append(h('button', { class: 'largo moldura', onclick: () => { tirarFolha(); jogo('lootsem ' + t) } }, 'Tirar a mochila deste tipo'))
    })
  }

  // ---------------------------------------------------------------- mensagens do jogo
  function encher(s, v, m) {
    const e = q(s), p = m ? Math.min(1, v / m) : 0
    e.firstChild.style.transform = `scaleX(${p})`
    e.lastChild.textContent = innerWidth < 420 && m > 9999 ? num(v) : `${num(v)} / ${num(m)}`
    return p
  }
  const R = {
    entrou() { morto = false; q('#morte')?.remove(); hud.hidden = false; aplicar(); pecasNoLugar(); document.getElementById('espera')?.remove(); if (!C.ajuda) { C.ajuda = true; salvar(); ajudaToques() } },
    saiu() { if (!morto) location.reload() },
    vida(d) {
      E.vida = d
      q('.vida').classList.toggle('pouco', encher('.vida', d.hp, d.hpm) < .3)
      encher('.mana', d.mp, d.mpm)
      q('#nivel b').textContent = d.lv
      q('#nivel i').style.width = porcento(d.xp) + '%'
    },
    equip(d) { E.equip = d; redesenhar('equip'); desenharAtalhos() },
    malas(d) { E.malas = lista(d); desenharMalas(); desenharAtalhos() },
    perto(d) { E.perto = lista(d); redesenhar('perto'); if (npc && !E.perto.some(b => b.nome === npc.nome)) fecharNpc() },
    alvo(d) {
      E.alvo = d
      const a = q('#alvo')
      a.hidden = !d.id
      a.querySelector('b').textContent = d.nome
      a.querySelector('i').style.cssText = `width:${d.hp}%;background:${cor(d.hp)}`
      redesenhar('perto')
    },
    skills(d) { E.skills = d; redesenhar('skills') },
    faixa(f) { hud.style.setProperty('--faixa', f ? `calc(${f * 100}% + 2px)` : '0px') },
    modo(d) { E.modo = d; redesenhar('equip') },
    // Janela do proprio cliente: aumenta os pontos da tela ate ela caber inteira, e volta depois
    janela([l, a]) {
      janelaAgora = [l, a]
      hud.classList.toggle('janela', l > 0)
      const k = l ? Math.min(3.2, Math.max(1, (l + 12) / innerWidth, (a + 12) / innerHeight)) : escalaNormal
      if (Math.abs(k - Module.escala) > .01) { Module.escala = k; dispatchEvent(new Event('resize')) }
    },
    magias(d) {
      todasMagias = lista(d)
      // As que saem com um toque so: sao as da sugestao e da automacao
      magias = todasMagias.filter(m => !m.cria && !m.falta && !(m.f in PEDEM))
      if (!C.ats) sugerir()
      desenharAtalhos()
      if (!C.auto) criarAuto()
      // A primeira cura aprendida ja entra sozinha
      const sabe = m => m && magias.find(x => x.id === m.id)
      C.auto.cura.m = sabe(C.auto.cura.m) || magias.filter(m => ehCura(m) && !/recovery/i.test(m.n)).pop() || null
      for (const k of ['mag1', 'mag2']) if (!(C.auto[k].m = sabe(C.auto[k].m) || null)) C.auto[k].on = false
      salvar()
      mandarAuto()
      mandarFiltro()
    },
    menu(d) { folha(d.titulo || 'O que fazer?', c => c.append(...d.opcoes.map((t, i) => h('button', { class: 'opcao', onclick: () => { tirarFolha(); jogo('opcao ' + (i + 1)) } }, t)))) },
    mira(v) {
      hud.classList.toggle('mira', v)
      q('#dica')?.remove()
      if (v) hud.append(h('div', { id: 'dica', class: 'moldura' }, 'Toque onde quer usar', h('button', { class: 'moldura', onclick: () => jogo('cancelamira') }, 'Cancelar')))
    },
    espera(d) { esperas.set(d.magia != null ? 'm' + d.magia : 'g' + d.grupo, { fim: performance.now() + d.ms, ms: d.ms }); girarEsperas(); girarAuto() },
    fala(d) {
      if ([9, 34, 35, 43, 44].includes(d.modo)) return
      const doNpc = d.modo === 10 || d.modo === 51
      anotar(doNpc ? 'f-npc' : 'f-fala', d.de, d.texto)
      if (doNpc) ouvirNpc(d.de, d.texto)
    },
    texto(d) {
      // Numeros de dano, cura e experiencia ja sobem no mapa; na conversa so atrapalham
      if ([21, 22, 23, 24, 25, 26, 27, 41].includes(d.modo)) return
      const t = d.texto.replace(/\{\d+\|([^}]*)\}/g, '$1')
      // O robo usa pocao e runa sem parar: nao encher a tela com isso
      if (C.auto?.on && /^Using one of/.test(t)) return
      if (C.avisoLoot || !/^Loot of /.test(t)) avisar(t)
      anotar(d.modo === 20 ? 'f-olhar' : d.modo === 17 ? 'f-ruim' : 'f-jogo', '', t)
    },
    atalhar, oi: () => cumprimentar(),
    onde(d) { Mi.onde = d; pintar() },
    pontos(d) { Mi.pontos = lista(d); pintar() },
    visto: verCaverna,
    pegou() { tremer(14) },
    namao: naMao,
    loot(d) { Lo.principal = d.principal; Lo.onde = Object.fromEntries(lista(d.onde)); if (q('#t-loot')) telaLoot() },
    mochilas(d) { Lo.malas = lista(d) },
    lootitem({ id, nome }) {
      folha(nome, c => c.append(h('p', { class: 'vazia' }, filtro().modo === 'pular' ? 'Agora você pega tudo, menos o que está na lista de pular.' : 'Agora você só pega o que está na lista de coletar.'),
        ...[['pular', 'Pular no loot'], ['pegar', 'Coletar no loot']].map(([k, n]) => h('button', { class: 'opcao', onclick: () => {
          mudarLista(k, id, nome)
          tirarFolha()
          avisar(naLista(k, id) ? `${nome}: na lista de ${k === 'pular' ? 'pular' : 'coletar'}.` : `${nome}: fora da lista.`)
        } }, naLista(k, id) ? `Tirar da lista de ${k === 'pular' ? 'pular' : 'coletar'}` : n)),
        h('button', { class: 'opcao', onclick: () => { tirarFolha(); abrirLoot() } }, 'Abrir o menu de loot')))
    },
    lootaqui({ ref, nome }) {
      folha('Guardar aqui: ' + nome, c => c.append(...TIPOS.map(([t, n, icone]) => linhaItem(icone, n, '', '', () => { tirarFolha(); jogo(`loot ${t} ${ref}`) }))))
    },
    tenho(d) { const mudou = JSON.stringify(d) !== JSON.stringify(tenho); tenho = d; if (mudou) aoContar?.() },
    restam(d) { restam = d; contarAuto() },
    usou({ k, ms }) { esperas.set('k' + k, { fim: performance.now() + ms, ms }); girarAuto() },
    loja(d) { if (!d) return tirarTela('loja'); L.itens = lista(d); L.aba = L.itens.some(i => i[3]) ? 'c' : 'v'; L.busca = ''; telaLoja() },
    bens(d) { L.ouro = d.ouro; L.tenho = new Map(lista(d.itens)); if (q('#t-loja')) listarLoja() },
    stash(d) { S.itens = lista(d); telaStash() },
    catalogo(d) { M.catalogo = lista(d); if (q('#t-loot')) telaLoot() },
    mercado(d) { if (!d) return tirarTela('mercado'); M.depot = lista(d.depot); M.ouro = d.ouro; if (!q('#t-mercado')) { M.aba = 'itens'; M.item = null } telaMercado() },
    ofertas(d) { M.ouro = d.ouro; M.ofertas = { compra: lista(d.compra), venda: lista(d.venda) }; if (q('#t-mercado') && (M.item || M.aba !== 'itens')) telaMercado() },
    aviso: avisar, morreu() {
      morto = true
      for (const n of ['loja', 'stash', 'mercado', 'npc', 'auto', 'loot']) tirarTela(n)
      npc = null
      tirarFolha()
      const voltar = h('button', { class: 'largo moldura', onclick: () => { voltar.disabled = true; voltar.textContent = 'Voltando...'; jogo('renascer') } }, 'Voltar ao jogo')
      hud.append(h('div', { id: 'morte' }, h('div', {}, h('b', {}, 'Você morreu'), h('p', {}, 'Você volta no templo da sua cidade.'), voltar)))
    }
  }
  function receber(linha) {
    const i = linha.indexOf('KUI:')
    if (i < 0 || !hud) return false
    const s = linha.slice(i + 4), e = s.indexOf(' ')
    try { R[s.slice(0, e)]?.(JSON.parse(s.slice(e + 1))) } catch (x) { console.error('HUD', s.slice(0, 80), x) }
    return true
  }

  // ---------------------------------------------------------------- montagem
  function aplicar() {
    // ver: 0 = tudo, 1 = so vida, direcional e atalhos, 2 = so o jogo
    const arrumando = hud.classList.contains('arrumar')
    hud.className = [['', 'limpo', 'nada'][C.ver], C.canhoto ? 'canhoto' : '', C.tam, arrumando ? 'arrumar' : '', janelaAgora[0] ? 'janela' : '', ''].join(' ')
    // Minimapa no alto da tela: o alvo e as dicas abrem espaco para ele
    const m = q('#mini')
    m.hidden = !C.mini
    if (C.mini && !C.ver && m.offsetTop < 120) hud.classList.add(m.offsetLeft + m.offsetWidth / 2 < innerWidth / 2 ? 'miniEsq' : 'miniDir')
    q('#zona').hidden = !C.joy
    q('#zona').classList.toggle('dica', !C.sabe)
    q('#atalhos').hidden = !C.atalhos
    q('#topo').hidden = !C.barras
    q('#olho').classList.toggle('ligado', C.ver > 0)
    jogo('mini ' + (C.mini ? 1 : 0))
    jogo('nomes ' + (C.nomes ? 1 : 0))
  }

  // O direcional nasce onde o dedo encosta: o centro e aquele ponto, e acompanha se o dedo for longe
  function direcional() {
    const R = 46, bola = h('i'), j = h('div', { id: 'joy', html: '<svg viewBox="0 0 138 138"><path d="M62 17l7-7 7 7M62 121l7 7 7-7M17 62l-7 7 7 7M121 62l7 7-7 7"/></svg>' }, bola)
    const zona = h('div', { id: 'zona' }, j)
    let quem = null, ultima = null, cx = 0, cy = 0, andou = false, segundo = false, levando = false, feito = false, t1, t2
    const ir = d => { if (d === ultima) return; ultima = d; jogo(d == null ? 'para' : 'anda ' + d) }
    const centro = () => { j.style.left = cx + 'px'; j.style.top = cy + 'px' }
    const mexer = e => {
      let x = e.clientX - cx, y = e.clientY - cy, d = Math.hypot(x, y)
      if (d > R) {
        const sobra = (d - R) / d
        if (d > R * 1.5) { cx += x * sobra; cy += y * sobra; centro() }
        x *= R / d; y *= R / d
      }
      bola.style.transform = `translate(${x}px,${y}px)`
      if (d < 13) return ir(null)
      if (!andou) { andou = true; if (!C.sabe) { C.sabe = true; salvar(); zona.classList.remove('dica') } }
      // Retas mais largas que as diagonais: andar torto sem querer e pior que errar a diagonal
      const a = (Math.atan2(x, -y) * 180 / Math.PI + 360) % 360, reto = Math.round(a / 90)
      ir(Math.abs(a - reto * 90) <= 29 ? reto % 4 : 4 + Math.floor(a / 90))
    }
    zona.addEventListener('pointerdown', e => {
      if (quem != null || e.button) return
      document.activeElement?.blur?.()
      quem = e.pointerId; cx = e.clientX; cy = e.clientY; andou = levando = feito = false
      const x = cx, y = cy
      segundo = ehSegundo(x, y)
      if (segundo) jogo('segundo')
      // Parado um instante em cima de um item: o dedo leva o item em vez de andar
      clearTimeout(t1); clearTimeout(t2)
      t1 = setTimeout(() => { if (!andou && !segundo) pegarDoMapa(x, y, () => { if (andou || quem == null) return; levando = true; zona.classList.remove('usando') }) }, 280)
      t2 = setTimeout(() => {
        if (andou) return
        feito = true
        largarMao(false)
        zona.classList.remove('usando')
        tremer(14)
        jogo('segura ' + (segundo ? 'antes' : ponto(x, y)))
      }, segundo ? 450 : 900)
      centro(); bola.style.transform = ''
      zona.classList.add('usando')
      prender(zona, e)
    })
    zona.addEventListener('pointermove', e => {
      if (e.pointerId !== quem || feito) return
      if (!levando) { mexer(e); if (andou) { clearTimeout(t1); clearTimeout(t2); if (mao && !mao.e) mao = null } return }
      if (Math.hypot(e.clientX - cx, e.clientY - cy) > 11) clearTimeout(t2)
      moverMao(e.clientX, e.clientY)
    })
    const fim = e => {
      if (e.pointerId !== quem) return
      const parado = Math.hypot(e.clientX - cx, e.clientY - cy) <= 11
      quem = null
      clearTimeout(t1); clearTimeout(t2)
      if (e.type === 'pointerup' && (!andou || feito)) engolirClique()
      zona.classList.remove('usando')
      ir(null)
      if (levando && !feito) return largarMao(e.type === 'pointerup' && !parado)
      if (mao && !levando) mao = null
      if (feito) return
      // Toque sem arrastar continua valendo como toque no mapa
      if (!andou && e.type === 'pointerup') tocarMapa(e.clientX, e.clientY, segundo)
    }
    zona.addEventListener('pointerup', fim)
    zona.addEventListener('pointercancel', fim)
    return zona
  }

  // ---------------------------------------------------------------- arrumar a tela
  const PECAS = '#topo,#olho,#dock,#atalhos,#mini'
  const pecasNoLugar = () => { hud.querySelectorAll(PECAS).forEach(noLugar); aplicar() }
  function arrumar() {
    for (const n in PAINEIS) q('#p-' + n)?.remove()
    q('#chat')?.remove()
    marcar()
    C.ver = 0
    aplicar()
    hud.classList.add('arrumar')
    const fim = () => { hud.classList.remove('arrumar'); barra.remove(); salvar() }
    const barra = h('div', { id: 'barra', class: 'moldura' }, h('p', {}, 'Arraste cada parte para onde quiser'),
      h('button', { class: 'moldura', onclick: () => { for (const e of hud.querySelectorAll(PECAS)) delete C.pos[lado() + e.id]; pecasNoLugar() } }, 'Padrão'), h('button', { class: 'moldura ligado', onclick: fim }, 'Pronto'))
    hud.append(barra)
  }
  function ligarArrumar() {
    const naBarra = e => e.target.closest?.('#barra')
    hud.addEventListener('click', e => { if (hud.classList.contains('arrumar') && !naBarra(e)) e.stopPropagation() }, true)
    hud.addEventListener('pointerdown', e => {
      if (!hud.classList.contains('arrumar') || naBarra(e)) return
      e.stopPropagation()
      const p = e.target.closest(PECAS)
      if (!p) return
      const c = p.getBoundingClientRect(), dx = e.clientX - c.left, dy = e.clientY - c.top
      const mover = m => { if (m.pointerId === e.pointerId) colocar(p, m.clientX - dx, m.clientY - dy) }
      const soltar = m => {
        if (m.pointerId !== e.pointerId) return
        removeEventListener('pointermove', mover); removeEventListener('pointerup', soltar); removeEventListener('pointercancel', soltar)
        const n = p.getBoundingClientRect()
        C.pos[lado() + p.id] = [n.left, n.top]
        salvar()
      }
      addEventListener('pointermove', mover); addEventListener('pointerup', soltar); addEventListener('pointercancel', soltar)
    }, true)
  }

  function iniciar(nome) {
    chave = 'hud-' + nome
    escalaNormal = Module.escala
    try { C = { ...C, ...JSON.parse(localStorage.getItem(chave) || '{}') } } catch { }
    FS.mkdir('/k')
    try { PALAVRAS = JSON.parse(FS.readFile('/npcs.json', { encoding: 'utf8' })) } catch { }
    try { Mi.lugares = JSON.parse(FS.readFile('/lugares.json', { encoding: 'utf8' })) } catch { }
    try { abrirBanco() } catch { }
    folhaIcones = URL.createObjectURL(new Blob([FS.readFile('/data/images/game/spells/spell-icons-32x32.png')], { type: 'image/png' }))
    const im = new Image()
    im.onload = () => { larguraIcones = im.width; desenharAtalhos() }
    im.src = folhaIcones
    const d = (n, ic, t, f) => h('button', { class: 'redondo moldura', 'data-dock': n, 'aria-label': t, html: svg(ic), onclick: f })
    hud = h('div', { id: 'hud', hidden: '' },
      areaDoMapa(), direcional(),
      h('div', { id: 'topo' },
        h('div', { id: 'nivel', class: 'moldura' }, h('small', {}, 'Nível'), h('b'), h('i')),
        h('div', { class: 'barra vida' }, h('i'), h('span')), h('div', { class: 'barra mana' }, h('i'), h('span'))),
      h('div', { id: 'alvo', class: 'moldura', hidden: '' }, h('b'), h('div', {}, h('i')), h('button', { html: svg('x').replace('<svg', '<svg width="15" height="15"'), 'aria-label': 'Parar de atacar', onclick: () => jogo('solta') })),
      h('div', { id: 'avisos' }), h('div', { id: 'atalhos' }), minimapa(),
      h('nav', { id: 'dock' },
        d('menu', 'menu', 'Menu', () => alternar('menu')), d('equip', 'armadura', 'Equipamento', () => alternar('equip')),
        d('mala', 'mala', 'Mochila', () => E.malas.length ? E.malas.forEach(m => jogo('fecha ' + m.id)) : jogo('mochila')),
        gesto(d('auto', 'auto', 'Automação', null), { toque: () => q('#t-auto') ? tirarTela('auto') : telaAuto(), segura: () => ligarAuto(!C.auto.on) }), d('perto', 'perto', 'Por perto', () => alternar('perto')), d('chat', 'chat', 'Conversa', chat), d('skills', 'barras', 'Habilidades', () => alternar('skills'))),
      h('button', { id: 'olho', class: 'redondo moldura', 'aria-label': 'Mostrar ou esconder a tela', html: svg('olho'), onclick: () => { C.ver = (C.ver + 1) % 3; salvar(); aplicar() } }))
    document.body.append(hud)
    ligarArrumar()
    addEventListener('resize', () => setTimeout(() => {
      if (janelaAgora[0]) R.janela(janelaAgora)
      hud.querySelectorAll('.painel').forEach(noLugar); aplicar(); desenharAtalhos(); pecasNoLugar(); pintar() }, 60))
  }
  return { iniciar, receber }
})()
