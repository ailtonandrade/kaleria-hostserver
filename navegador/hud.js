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

  let morto = false, escalaNormal = 1, janelaAgora = [0, 0], hud, seq = 1, chave = 'hud', folhaIcones = null, larguraIcones = 1, magias = []
  const esperas = new Map(), linhas = []
  const E = { vida: {}, equip: [], malas: [], perto: [], alvo: {}, skills: { lista: [] }, modo: {} }
  let C = { joy: true, atalhos: true, barras: true, nomes: true, avisos: true, canhoto: false, tam: 'm', qtd: 9, ver: 0, ats: null, pos: {} }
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

  // Um lugar de item: toque usa ou abre, segurar mostra opcoes, arrastar move
  function vaga(ref, item, icone) {
    const e = h('div', { class: 'vaga' + (item ? ' cheia' : ''), 'data-ref': ref, html: item || !icone ? '' : svg(icone) })
    if (!item) return e
    e.append(img(item))
    if (item[1] > 1) e.append(h('span', { class: 'qt' }, String(item[1])))
    const limpar = () => hud.querySelectorAll('.sobre').forEach(s => s.classList.remove('sobre'))
    return gesto(e, {
      toque: () => jogo('item ' + ref), segura: () => jogo('menuitem ' + ref),
      arrasta: {
        imagem: () => img(item),
        sobre: (x, y) => { limpar(); document.elementFromPoint(x, y)?.closest('.vaga,.at')?.classList.add('sobre') },
        solta: (x, y, valeu) => {
          limpar()
          const a = valeu && document.elementFromPoint(x, y)
          if (!a) return
          const v = a.closest('[data-ref]'), t = a.closest('[data-at]')
          if (t) escolherModo(+t.dataset.at, item)
          else if (v) { if (v.dataset.ref !== ref) jogo(`mover ${ref} ${v.dataset.ref}`) }
          else if (a.id === 'toque') jogo(`mover ${ref} m${ponto(x, y)}`)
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
          ...[['Direcional', 'joy'], ['Atalhos', 'atalhos'], ['Vida e mana', 'barras'], ['Nomes no mapa', 'nomes'], ['Mensagens na tela', 'avisos'], ['Modo canhoto', 'canhoto']].map(x => chave(...x)),
          opcoes('Tamanho dos atalhos', 'tam', [['p', 'P'], ['m', 'M'], ['g', 'G']]),
          opcoes('Quantos atalhos', 'qtd', [[6, '6'], [9, '9'], [12, '12']]),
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
    jogo(a.t === 'alvo' ? 'proximo' : a.t === 'm' ? 'fala ' + a.m.f : `atalho ${a.id} ${a.modo}`)
  }

  function desenharAtalhos() {
    if (!C.ats) return
    const g = q('#atalhos'), tam = { p: 38, m: 44, g: 52 }[C.tam]
    g.style.setProperty('--col', lado() === 'd' && C.qtd === 12 ? 4 : 3)
    g.replaceChildren(...Array.from({ length: C.qtd }, (_, n) => {
      const a = C.ats[n], e = h('div', { class: 'at moldura' + (!a ? ' vazio' : a.t === 'alvo' ? ' atacar' : ''), 'data-at': n })
      if (!a || a.t === 'alvo') e.innerHTML = svg(a ? 'espadas' : 'mais')
      else if (a.t === 'm') e.append(iconeMagia(a.m.i, tam))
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

  function escolher(n, aba = 'm') {
    folha('O que vai neste atalho?', (c, p) => {
      const b = (k, t) => h('button', { class: 'moldura' + (k === aba ? ' ligado' : ''), onclick: () => escolher(n, k) }, t)
      p.insertBefore(h('div', { class: 'abas' }, b('m', 'Magias'), b('i', 'Itens'), b('f', 'Texto'), b('o', 'Outros')), c)
      if (aba === 'm') {
        if (!magias.length) return c.append(h('p', { class: 'vazia' }, 'Você ainda não tem magias neste nível.'))
        c.append(...magias.map(m => h('button', { class: 'magia', onclick: () => guardar(n, { t: 'm', m }) }, iconeMagia(m.i, 36), h('span', {}, m.n, h('small', {}, m.f)), h('em', {}, m.mp + ' mana'))))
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

  // ---------------------------------------------------------------- mensagens do jogo
  function encher(s, v, m) {
    const e = q(s), p = m ? Math.min(1, v / m) : 0
    e.firstChild.style.transform = `scaleX(${p})`
    e.lastChild.textContent = innerWidth < 420 && m > 9999 ? num(v) : `${num(v)} / ${num(m)}`
    return p
  }
  const R = {
    entrou() { morto = false; q('#morte')?.remove(); hud.hidden = false; aplicar(); pecasNoLugar(); document.getElementById('espera')?.remove() },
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
    magias(d) { magias = lista(d); if (!C.ats) sugerir(); desenharAtalhos() },
    menu(d) { folha(d.titulo || 'O que fazer?', c => c.append(...d.opcoes.map((t, i) => h('button', { class: 'opcao', onclick: () => { tirarFolha(); jogo('opcao ' + (i + 1)) } }, t)))) },
    mira(v) {
      hud.classList.toggle('mira', v)
      q('#dica')?.remove()
      if (v) hud.append(h('div', { id: 'dica', class: 'moldura' }, 'Toque onde quer usar', h('button', { class: 'moldura', onclick: () => jogo('cancelamira') }, 'Cancelar')))
    },
    espera(d) { esperas.set(d.magia != null ? 'm' + d.magia : 'g' + d.grupo, { fim: performance.now() + d.ms, ms: d.ms }); girarEsperas() },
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
      avisar(t)
      anotar(d.modo === 20 ? 'f-olhar' : d.modo === 17 ? 'f-ruim' : 'f-jogo', '', t)
    },
    atalhar, oi: () => cumprimentar(),
    loja(d) { if (!d) return tirarTela('loja'); L.itens = lista(d); L.aba = L.itens.some(i => i[3]) ? 'c' : 'v'; L.busca = ''; telaLoja() },
    bens(d) { L.ouro = d.ouro; L.tenho = new Map(lista(d.itens)); if (q('#t-loja')) listarLoja() },
    stash(d) { S.itens = lista(d); telaStash() },
    catalogo(d) { M.catalogo = lista(d) },
    mercado(d) { if (!d) return tirarTela('mercado'); M.depot = lista(d.depot); M.ouro = d.ouro; if (!q('#t-mercado')) { M.aba = 'itens'; M.item = null } telaMercado() },
    ofertas(d) { M.ouro = d.ouro; M.ofertas = { compra: lista(d.compra), venda: lista(d.venda) }; if (q('#t-mercado') && (M.item || M.aba !== 'itens')) telaMercado() },
    aviso: avisar, morreu() {
      morto = true
      for (const n of ['loja', 'stash', 'mercado', 'npc']) tirarTela(n)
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
    hud.className = [['', 'limpo', 'nada'][C.ver], C.canhoto ? 'canhoto' : '', C.tam, arrumando ? 'arrumar' : '', janelaAgora[0] ? 'janela' : ''].join(' ')
    q('#zona').hidden = !C.joy
    q('#zona').classList.toggle('dica', !C.sabe)
    q('#atalhos').hidden = !C.atalhos
    q('#topo').hidden = !C.barras
    q('#olho').classList.toggle('ligado', C.ver > 0)
    jogo('nomes ' + (C.nomes ? 1 : 0))
  }

  // O direcional nasce onde o dedo encosta: o centro e aquele ponto, e acompanha se o dedo for longe
  function direcional() {
    const R = 46, bola = h('i'), j = h('div', { id: 'joy', html: '<svg viewBox="0 0 138 138"><path d="M62 17l7-7 7 7M62 121l7 7 7-7M17 62l-7 7 7 7M121 62l7 7-7 7"/></svg>' }, bola)
    const zona = h('div', { id: 'zona' }, j)
    let quem = null, ultima = null, cx = 0, cy = 0, andou = false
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
      quem = e.pointerId; cx = e.clientX; cy = e.clientY; andou = false
      centro(); bola.style.transform = ''
      zona.classList.add('usando')
      prender(zona, e)
    })
    zona.addEventListener('pointermove', e => { if (e.pointerId === quem) mexer(e) })
    const fim = e => {
      if (e.pointerId !== quem) return
      quem = null
      zona.classList.remove('usando')
      ir(null)
      // Toque sem arrastar continua valendo como toque no mapa
      if (!andou && e.type === 'pointerup') jogo('toque ' + ponto(e.clientX, e.clientY))
    }
    zona.addEventListener('pointerup', fim)
    zona.addEventListener('pointercancel', fim)
    return zona
  }

  // ---------------------------------------------------------------- arrumar a tela
  const PECAS = '#topo,#olho,#dock,#atalhos'
  const pecasNoLugar = () => hud.querySelectorAll(PECAS).forEach(noLugar)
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
    folhaIcones = URL.createObjectURL(new Blob([FS.readFile('/data/images/game/spells/spell-icons-32x32.png')], { type: 'image/png' }))
    const im = new Image()
    im.onload = () => { larguraIcones = im.width; desenharAtalhos() }
    im.src = folhaIcones
    const d = (n, ic, t, f) => h('button', { class: 'redondo moldura', 'data-dock': n, 'aria-label': t, html: svg(ic), onclick: f })
    hud = h('div', { id: 'hud', hidden: '' },
      gesto(h('div', { id: 'toque' }), { toque: (x, y) => { document.activeElement?.blur?.(); jogo('toque ' + ponto(x, y)) }, segura: (x, y) => jogo('segura ' + ponto(x, y)) }), direcional(),
      h('div', { id: 'topo' },
        h('div', { id: 'nivel', class: 'moldura' }, h('small', {}, 'Nível'), h('b'), h('i')),
        h('div', { class: 'barra vida' }, h('i'), h('span')), h('div', { class: 'barra mana' }, h('i'), h('span'))),
      h('div', { id: 'alvo', class: 'moldura', hidden: '' }, h('b'), h('div', {}, h('i')), h('button', { html: svg('x').replace('<svg', '<svg width="15" height="15"'), 'aria-label': 'Parar de atacar', onclick: () => jogo('solta') })),
      h('div', { id: 'avisos' }), h('div', { id: 'atalhos' }),
      h('nav', { id: 'dock' },
        d('menu', 'menu', 'Menu', () => alternar('menu')), d('equip', 'armadura', 'Equipamento', () => alternar('equip')),
        d('mala', 'mala', 'Mochila', () => E.malas.length ? E.malas.forEach(m => jogo('fecha ' + m.id)) : jogo('mochila')),
        d('perto', 'perto', 'Por perto', () => alternar('perto')), d('chat', 'chat', 'Conversa', chat), d('skills', 'barras', 'Habilidades', () => alternar('skills'))),
      h('button', { id: 'olho', class: 'redondo moldura', 'aria-label': 'Mostrar ou esconder a tela', html: svg('olho'), onclick: () => { C.ver = (C.ver + 1) % 3; salvar(); aplicar() } }))
    document.body.append(hud)
    ligarArrumar()
    addEventListener('resize', () => setTimeout(() => {
      if (janelaAgora[0]) R.janela(janelaAgora)
      hud.querySelectorAll('.painel').forEach(noLugar); desenharAtalhos(); pecasNoLugar() }, 60))
  }
  return { iniciar, receber }
})()
