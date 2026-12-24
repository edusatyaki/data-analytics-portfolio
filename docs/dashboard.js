// Sales dashboard on the home page. Data: docs/data/olist.json, built by make_dashboard.py and placed in the page.
(() => {
  const box = document.getElementById('dash'), D = JSON.parse(document.getElementById('olist').textContent), $ = s => box.querySelector(s);
  const NAMES = {SP:'São Paulo',RJ:'Rio de Janeiro',MG:'Minas Gerais',RS:'Rio Grande do Sul',PR:'Paraná',SC:'Santa Catarina',BA:'Bahia',DF:'Distrito Federal',GO:'Goiás',ES:'Espírito Santo',PE:'Pernambuco',CE:'Ceará',PA:'Pará',MT:'Mato Grosso',MA:'Maranhão',MS:'Mato Grosso do Sul',PB:'Paraíba',PI:'Piauí',RN:'Rio Grande do Norte',AL:'Alagoas',SE:'Sergipe',TO:'Tocantins',RO:'Rondônia',AM:'Amazonas',AC:'Acre',AP:'Amapá',RR:'Roraima'};
  const MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  const month = i => { const [y, m] = D.months[i].split('-'); return [MON[m - 1], y]; };
  const money = v => 'R$' + (v >= 1e6 ? (v / 1e6).toFixed(1) + 'M' : v >= 1e4 ? Math.round(v / 1e3) + 'k' : Math.round(v).toLocaleString('en-US'));
  const num = v => v.toLocaleString('en-US'), pct = (a, b) => b ? a / b * 100 : 0;
  let year = 'all', state = -1, at = -1, view = [];
  const inYear = i => year === 'all' || D.months[i].startsWith(year);
  const sum = rows => rows.reduce((t, r) => { D.cols.forEach((c, k) => t[c] += r[k + 2]); return t; }, Object.fromEntries(D.cols.map(c => [c, 0])));
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const NS = 'http://www.w3.org/2000/svg', svg = $('#sales'), tip = $('.tip');
  const add = (tag, a, text) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); if (text != null) e.textContent = text; svg.append(e); return e; };

  const sel = $('#state');
  D.states.map((s, i) => [NAMES[s], i]).sort((a, b) => a[0].localeCompare(b[0])).forEach(([n, i]) => sel.add(new Option(n, i)));

  let geo;
  function sales() {
    const w = svg.clientWidth, h = 250, L = 46, B = 40, T = 12; if (!w) return;
    svg.replaceChildren(); svg.setAttribute('viewBox', `0 0 ${w} ${h}`);
    const top = Math.max(1, ...view.map(v => v.first + v.again)), p = 10 ** Math.floor(Math.log10(top / 3)), step = [1, 2, 5, 10].map(k => k * p).find(s => s * 4 >= top), max = Math.ceil(top / step) * step;
    const y = v => h - B - v / max * (h - B - T), band = (w - L) / view.length, bw = Math.min(24, band * .72);
    for (let v = 0; v <= max + 1e-6; v += step) { add('line', {x1: L, x2: w, y1: y(v), y2: y(v), class: v ? 'gl' : 'ax'}); add('text', {x: L - 8, y: y(v) + 4, 'text-anchor': 'end'}, !v ? '0' : max >= 1e6 ? (v / 1e6).toFixed(1) + 'M' : max >= 5e3 ? Math.round(v / 100) / 10 + 'k' : Math.round(v)); }
    view.forEach((v, i) => {
      const x = L + band * (i + .5) - bw / 2, a = y(v.first), hot = i === at ? ' hot' : '', col = (x, y0, y1, c) => { const H = y1 - y0; if (H <= 0) return; const r = Math.min(4, H, bw / 2); add('path', {d: `M${x} ${y1}V${y0 + r}q0 ${-r} ${r} ${-r}h${bw - 2 * r}q${r} 0 ${r} ${r}V${y1}z`, class: c + hot}); };
      const bh = y(0) - y(v.again);
      if (bh >= 1) { add('rect', {x, y: a, width: bw, height: Math.max(0, y(0) - a), class: 's1' + hot}); col(x, a - 2 - bh, a - 2, 's2'); } else col(x, a, y(0), 's1');
      const [m, yr] = month(v.i), every = band < 17 ? 3 : band < 30 ? 2 : 1;
      if (i % every === 0) add('text', {x: x + bw / 2, y: h - 20, 'text-anchor': 'middle'}, m);
      if (i === 0 || m === 'Jan') add('text', {x: x + bw / 2, y: h - 3, 'text-anchor': i ? 'middle' : 'start', dx: i ? 0 : -bw / 2, class: 'yr'}, yr);
    });
    geo = {L, band, w};
  }
  function show(i) {
    at = i; sales(); if (i < 0) { tip.hidden = true; return; }
    const v = view[i], [m, y] = month(v.i); tip.replaceChildren(el('b', '', `${m} ${y}`));
    [['k1', v.first, 'first orders'], ['k2', v.again, 'returning customers'], ['', v.orders, 'orders']].forEach(([k, n, t]) => { const r = el('span'); if (k) r.append(el('i', k)); r.append(el('strong', '', k ? money(n) : num(n)), ' ' + t); tip.append(r); });
    tip.hidden = false; const c = geo.L + geo.band * (i + .5), W = tip.offsetWidth; tip.style.left = Math.max(0, Math.min(geo.w - W, c > geo.w / 2 ? c - W - 18 : c + 18)) + 'px';
  }
  svg.addEventListener('pointermove', e => { const x = e.clientX - svg.getBoundingClientRect().left, i = Math.floor((x - geo.L) / geo.band); const k = i >= 0 && i < view.length ? i : -1; if (k !== at) show(k); });
  svg.addEventListener('pointerleave', () => show(-1)); svg.addEventListener('blur', () => show(-1));
  svg.addEventListener('focus', () => { if (at < 0 && svg.matches(':focus-visible')) show(0); });
  svg.addEventListener('keydown', e => { const d = {ArrowRight: 1, ArrowLeft: -1}[e.key]; if (d) { e.preventDefault(); show(Math.max(0, Math.min(view.length - 1, at + d))); } });

  function draw() {
    const rows = D.rows.filter(r => inYear(r[0])), mine = state < 0 ? rows : rows.filter(r => r[1] === state), t = sum(mine), rev = t.first + t.again;
    view = D.months.map((_, i) => i).filter(inYear).map(i => ({i, ...sum(mine.filter(r => r[0] === i))}));
    $('#k-rev').textContent = money(rev); $('#k-ord').textContent = num(t.orders); $('#k-aov').textContent = t.priced ? 'R$' + Math.round(rev / t.priced) : 'n/a'; $('#k-ret').textContent = pct(t.again, rev).toFixed(1) + '%';
    const where = state < 0 ? 'Brazil' : NAMES[D.states[state]]; $('#where').textContent = where;
    svg.setAttribute('aria-label', `Monthly revenue in ${where}. Use the left and right arrow keys to read each month.`);
    at = -1; tip.hidden = true; sales();
    const by = D.states.map((_, i) => { const s = sum(rows.filter(r => r[1] === i)); return [i, s.first + s.again]; }).sort((a, b) => b[1] - a[1]), all = by.reduce((a, b) => a + b[1], 0), list = $('#states'); let shown = by.slice(0, 8);
    if (state >= 0 && !shown.some(s => s[0] === state)) shown = [...shown.slice(0, 7), by.find(s => s[0] === state)];
    const had = list.contains(document.activeElement) ? document.activeElement.dataset.i : null; list.replaceChildren();
    shown.forEach(([i, v]) => { const b = el('button', 'st'); b.type = 'button'; b.dataset.i = i; b.setAttribute('aria-pressed', i === state); const bar = el('i'); bar.style.width = Math.max(.5, pct(v, by[0][1])) + '%'; const track = el('span', 'tr'); track.append(bar); b.append(el('span', 'nm', NAMES[D.states[i]]), el('span', 'vl', pct(v, all).toFixed(1) + '%'), track); b.onclick = () => { state = state === i ? -1 : i; sel.value = state; draw(); }; list.append(b); });
    if (had) list.querySelector(`[data-i="${had}"]`)?.focus();
    [['late', t.lateLow, t.lateN], ['ok', t.okLow, t.okN]].forEach(([k, a, n]) => { const few = n < 30; $(`#${k}-b`).style.width = few ? 0 : pct(a, n) + '%'; $(`#${k}-v`).textContent = few ? 'Too few' : Math.round(pct(a, n)) + '%'; $(`#${k}-n`).textContent = `${num(n)} reviewed orders`; });
    const body = $('#rows'); body.replaceChildren(); view.forEach(v => { const r = el('tr'), h = el('th', '', month(v.i).join(' ')); h.scope = 'row'; r.append(h, el('td', '', money(v.first)), el('td', '', money(v.again)), el('td', '', num(v.orders))); body.append(r); });
  }
  box.querySelectorAll('[data-y]').forEach(b => b.onclick = () => { year = b.dataset.y; box.querySelectorAll('[data-y]').forEach(x => x.setAttribute('aria-pressed', x === b)); draw(); });
  sel.onchange = () => { state = +sel.value; draw(); };
  new ResizeObserver(() => { tip.hidden = true; at = -1; sales(); }).observe(svg.parentElement);
  draw();
})();
