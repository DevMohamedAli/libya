(() => {
  const $ = (id) => document.getElementById(id), all = (s) => [...document.querySelectorAll(s)], up = document.body.dataset.up, ask = new URLSearchParams(location.search);
  // the same spelling rule as plain() in collect.py
  const plain = (s) => s.replace(/[ـ‎‏‪-‮]/g, '').replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي').replace(/[^\p{L}\p{N}_]/gu, '');
  const words = (s) => s.trim().split(/\s+/).map(plain).filter(Boolean);
  const money = (x, n = 2) => x.toLocaleString('en-US', { minimumFractionDigits: n, maximumFractionDigits: n });
  const keep = (k, v) => { try { return v === undefined ? localStorage[k] : (localStorage[k] = v); } catch { return undefined; } };

  // old data says so
  all('.day').forEach((p) => {
    const days = Math.floor((Date.now() - new Date(p.dataset.day)) / 864e5);
    if (days > 4) { p.classList.add('old'); p.textContent += `، عدّى عليها ${days} يوم`; }
  });

  // filter on the prices and health pages
  const filter = $('filter');
  if (filter) {
    const rows = all('[data-q]'), blocks = all('section.block').filter((b) => b.querySelector('tbody [data-q]'));
    const run = () => {
      const w = words(filter.value); let n = 0, last;
      rows.forEach((r) => { r.hidden = !w.every((x) => r.dataset.q.includes(x)); if (!r.hidden) { n++; last = r; } if (r.open && !w.length) r.open = false; });
      blocks.forEach((b) => { b.hidden = !b.querySelector('tbody tr:not([hidden])'); });
      $('none').hidden = n > 0;
      if (w.length) { const same = rows.find((r) => !r.hidden && r.tagName === 'DETAILS' && r.dataset.q.startsWith(w.join('')) && r.dataset.q.split(' ')[0] === w.join('')); const one = same || (n === 1 && last); if (one && one.tagName === 'DETAILS') one.open = true; }
    };
    filter.value = ask.get('q') || ''; filter.oninput = run; if (filter.value) { run(); filter.scrollIntoView({ block: 'center' }); }
  }

  // city
  const city = $('city');
  if (city) {
    const show = () => all('.city').forEach((c) => { c.hidden = c.dataset.city !== city.value; });
    const want = ask.get('city') || keep('city'); if ([...city.options].some((o) => o.value === want)) city.value = want;
    city.onchange = () => { keep('city', city.value); show(); }; show();
  }

  // search over everything
  const box = $('all');
  if (box) {
    let list;
    const run = async () => {
      const w = words(box.value), out = $('found');
      if (!w.length) return out.replaceChildren();
      try { list = list || await (await fetch('data/search.json')).json(); } catch { out.innerHTML = '<li>ما قدرناش نحملو القائمة. شوف النت وعاود.</li>'; return; }
      if (w.join() !== words(box.value).join()) return;
      const hit = list.map((x) => [plain(x[0]), x]).filter(([k]) => w.every((y) => k.includes(y))).sort((a, b) => a[0].indexOf(w[0]) - b[0].indexOf(w[0])).slice(0, 8);
      out.replaceChildren(...(hit.length ? hit.map(([, x]) => {
        const li = document.createElement('li'), a = document.createElement('a'), b = document.createElement('b'), s = document.createElement('span');
        a.href = x[2]; b.textContent = x[0]; s.textContent = x[1]; a.append(b, s); li.append(a); return li;
      }) : [Object.assign(document.createElement('li'), { textContent: 'ما لقينا شي بالاسم هذا. جرّب كلمة أقصر.' })]));
    };
    box.oninput = run; if (box.value) run();
  }

  // papers you have ready, kept on this device
  all('.check').forEach((list) => {
    const boxes = [...list.querySelectorAll('input')], key = 'check-' + list.dataset.key, had = (keep(key) || '').split(',');
    const say = () => { const n = boxes.filter((b) => !b.checked).length; $('left').textContent = n ? `جهزت ${boxes.length - n} من ${boxes.length}` : 'كل شي جاهز.'; };
    boxes.forEach((b, i) => { b.checked = had.includes(String(i)); b.onchange = () => { keep(key, boxes.flatMap((x, j) => (x.checked ? j : [])).join()); say(); }; }); say();
  });

  // customs calculator
  const item = $('item');
  if (item) {
    const SAY = { تلفون: 'هواتف', موبايل: 'هواتف', نقال: 'هواتف', لابتوب: 'محمول معالجة', كمبيوتر: 'معالجه', حاسوب: 'معالجه', تلفزيون: 'تليفزيون', تلفزيونات: 'تليفزيون', شاشه: 'شاشات', كندشن: 'تكييف', مكيف: 'تكييف', سياره: '8703', سيارات: '8703', بطاريه: 'مدخرات', بطاريات: 'مدخرات', عطر: 'عطور', مكياج: 'ماكياج', حذاء: '64', احذيه: '64', سباط: '64', سبابيط: '64', ثلاجه: 'ثلاجات', غساله: 'غسيل', اثاث: 'اثاث', تايرات: 'اطارات', قوما: 'اطارات', ساعه: 'ساعات' };
    const form = $('duty'), figure = (id) => parseFloat($(id).value.replace(/[٠-٩]/g, (d) => '٠١٢٣٤٥٦٧٨٩'.indexOf(d)).replace(/[,\s٬]/g, '').replace('٫', '.') || 0);
    let data, pick;
    const owe = () => {
      const sum = figure('worth') + figure('ship'), rate = +$('in').selectedOptions[0].dataset.rate, part = $('arab').checked && pick[4] !== null ? pick[4] : pick[3];
      $('owed').textContent = pick[3] === null ? 'الصنف هذا ممنوع استيراده حسب التعريفة.' : !(sum >= 0) ? 'اكتب الثمن بالأرقام.' : part === 0 ? 'معفى. ضريبة الجمارك عليه صفر.' : `ضريبة الجمارك: ${money(sum * rate * part)} د.ل\n${+(part * 100).toFixed(1)}% من ${money(sum * rate)} د.ل`;
    };
    const choose = (x) => { pick = x; form.hidden = false; $('picked').replaceChildren(Object.assign(document.createElement('b'), { textContent: title(x) }), Object.assign(document.createElement('small'), { textContent: ` بند ${x[0]}` })); $('items').replaceChildren(); owe(); form.scrollIntoView({ block: 'nearest' }); };
    const title = (x) => { const g = x[2].map((i) => data.groups[i]), s = [x[1]]; while (g.length && (s[0].length < 26 || /^(غير|اخر|أخر|سعة|ذات|تزيد)/.test(s[0]))) s.unshift(g.pop()); return s.join('، '); };
    const look = async () => {
      const out = $('items'), typed = item.value; form.hidden = true;
      if (!typed.trim()) return out.replaceChildren();
      try { data = data || await (await fetch(`${up}data/tariff.json`)).json(); } catch { out.innerHTML = '<li>ما قدرناش نحملو التعريفة. شوف النت وعاود.</li>'; return; }
      if (typed !== item.value) return;
      data.keys = data.keys || { g: data.groups.map(plain), i: data.items.map((x) => plain(x[1])) };
      const w = words(words(typed).map((x) => SAY[x] || x).join(' ')), code = (SAY[plain(typed.trim())] || typed).replace(/[^\d.]/g, '');
      const hit = code.length > 1 ? data.items.filter((x) => x[0].startsWith(code)).slice(0, 40) : data.items.map((x, i) => {
        const own = data.keys.i[i], full = own + x[2].map((g) => data.keys.g[g]).join(' ');
        return w.every((y) => full.includes(y)) ? [w.filter((y) => own.includes(y)).length * 100 - own.length / 10 - (full.length > 600) * 5, x] : null;
      }).filter(Boolean).sort((a, b) => b[0] - a[0]).slice(0, 12).map((x) => x[1]);
      out.replaceChildren(...(hit.length ? hit.map((x) => {
        const li = document.createElement('li'), b = Object.assign(document.createElement('button'), { type: 'button' }), s = document.createElement('span');
        b.append(Object.assign(document.createElement('b'), { textContent: title(x) }), s); s.textContent = x[3] === null ? 'ممنوع' : x[3] ? `${+(x[3] * 100).toFixed(1)}%` : 'معفى';
        b.onclick = () => choose(x); li.append(b); return li;
      }) : [Object.assign(document.createElement('li'), { textContent: 'ما لقينا شي بالاسم هذا. جرّب كلمة أعم، ولا رقم البند.' })]));
    };
    item.oninput = look; form.oninput = owe; form.onsubmit = (ev) => ev.preventDefault();
  }

  // exchange: calculator and chart
  const cur = $('cur');
  if (!cur) return;
  const code = location.hash.slice(1); if ([...cur.options].some((o) => o.value === code)) cur.value = code;
  const count = () => {
    const o = cur.selectedOptions[0], way = document.querySelector('[name=way]:checked').value, per = +o.dataset.per;
    const n = parseFloat($('amount').value.replace(/[٠-٩]/g, (d) => '٠١٢٣٤٥٦٧٨٩'.indexOf(d)).replace(/[,\s٬]/g, '').replace('٫', '.'));
    const name = o.text.replace(/(^|\s)ال/g, '$1');
    $('result').textContent = !(n >= 0) ? 'اكتب المبلغ بالأرقام.' : `${money(n, n % 1 ? 2 : 0)} ${name} = ${money(n * o.dataset[way] / per)} د.ل\n${money(n, n % 1 ? 2 : 0)} د.ل = ${money(n * per / o.dataset[way])} ${name}`;
  };
  let data = [], days = 9999, seen = 0;
  const NS = 'http://www.w3.org/2000/svg', el = (t, a, text) => { const x = document.createElementNS(NS, t); for (const k in a) x.setAttribute(k, a[k]); if (text != null) x.textContent = text; return x; };
  const nice = (d) => new Date(d).toLocaleDateString('ar-LY-u-nu-latn', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
  const draw = () => {
    const host = $('chart'), W = host.clientWidth, H = 272, from = Date.now() - days * 864e5, pts = data.filter((p) => +new Date(p[0]) >= from).map((p) => [+new Date(p[0]), p[1], p[0]]);
    if (pts.length < 2) return;
    const ys = pts.map((p) => p[1]); let lo = Math.min(...ys), hi = Math.max(...ys); const raw = (hi - lo || hi * .02) / 4, mag = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].find((s) => s * mag >= raw) * mag;
    lo = Math.floor(lo / step) * step; hi = Math.ceil(hi / step) * step; if (hi === lo) hi += step;
    const L = 52, R = 14, T = 34, B = 26, x = (t) => L + (t - pts[0][0]) / (pts.at(-1)[0] - pts[0][0]) * (W - L - R), y = (v) => T + (hi - v) / (hi - lo) * (H - T - B);
    const name = cur.selectedOptions[0].text, svg = el('svg', { viewBox: `0 0 ${W} ${H}`, tabindex: 0, role: 'img', 'aria-label': `${name}: من ${pts[0][1]} في ${nice(pts[0][2])} إلى ${pts.at(-1)[1]} في ${nice(pts.at(-1)[2])}. الأسهم تتحرك بين الأيام.` });
    const dec = Math.max(0, Math.min(4, Math.ceil(-Math.log10(step)) + (step / 10 ** Math.floor(Math.log10(step)) === 2.5 ? 1 : 0)));
    for (let v = lo; v <= hi + step / 2; v += step) svg.append(el('line', { class: 'g', x1: L, x2: W - R, y1: y(v), y2: y(v) }), el('text', { x: L - 8, y: y(v) + 4, 'text-anchor': 'end' }, v.toFixed(dec)));
    const span = (pts.at(-1)[0] - pts[0][0]) / 864e5, marks = [];
    for (const d = new Date(pts[0][0]); +d <= pts.at(-1)[0]; d.setUTCDate(d.getUTCDate() + 1)) { if (span > 800 ? d.getUTCMonth() === 0 && d.getUTCDate() === 1 : span > 60 ? d.getUTCDate() === 1 : d.getUTCDay() === 0) marks.push([+d, span > 800 ? d.getUTCFullYear() : span > 60 ? `${d.getUTCMonth() + 1}/${d.getUTCFullYear()}` : `${d.getUTCDate()}/${d.getUTCMonth() + 1}`]); }
    const every = Math.ceil(marks.length / Math.max(2, Math.floor((W - L) / 80))); marks.filter((_, i) => i % every === 0).forEach(([t, s]) => svg.append(el('text', { x: Math.min(W - R - 18, Math.max(L + 10, x(t))), y: H - 6, 'text-anchor': 'middle' }, s)));
    svg.append(el('path', { class: 'l', d: pts.map((p, i) => `${i ? 'L' : 'M'}${x(p[0]).toFixed(1)} ${y(p[1]).toFixed(1)}`).join('') }));
    const line = el('line', { class: 'x', y1: T, y2: H - B }), dot = el('circle', { r: 5 }), tip = Object.assign(document.createElement('div'), { className: 'tip' }); svg.append(line, dot);
    let at = pts.length - 1;
    const point = (i) => { at = Math.max(0, Math.min(pts.length - 1, i)); const p = pts[at], px = x(p[0]); line.setAttribute('x1', px); line.setAttribute('x2', px); dot.setAttribute('cx', px); dot.setAttribute('cy', y(p[1])); tip.textContent = `${nice(p[2])}: ${p[1]} د.ل`; tip.style.left = Math.max(0, Math.min(W - tip.offsetWidth, px - tip.offsetWidth / 2)) + 'px'; };
    svg.onpointermove = svg.onpointerdown = (ev) => { const t = pts[0][0] + (ev.clientX - svg.getBoundingClientRect().left - L) / (W - L - R) * (pts.at(-1)[0] - pts[0][0]); let a = 0, b = pts.length - 1; while (b - a > 1) { const m = (a + b) >> 1; pts[m][0] < t ? a = m : b = m; } point(t - pts[a][0] < pts[b][0] - t ? a : b); };
    svg.onpointerleave = () => point(pts.length - 1);
    svg.onkeydown = (ev) => { const d = { ArrowLeft: -1, ArrowRight: 1, PageUp: -30, PageDown: 30 }[ev.key]; if (d) { ev.preventDefault(); point(at + d); } };
    host.replaceChildren(svg, tip); point(at);
  };
  const load = async () => {
    const mine = ++seen, name = cur.selectedOptions[0].text; count(); $('chartT').textContent = `${name} مقابل الدينار`;
    try { const d = await (await fetch(`${up}data/rates/${cur.value}.json`)).json(); if (mine !== seen) return; data = d; } catch { if (mine === seen) $('chart').textContent = 'ما قدرناش نحملو الأرشيف. شوف النت وعاود افتح الصفحة.'; return; }
    draw();
    const years = {}; data.forEach(([d, v]) => (years[d.slice(0, 4)] = years[d.slice(0, 4)] || []).push(v));
    document.querySelector('#years tbody').innerHTML = Object.keys(years).sort().reverse().map((y) => { const v = years[y]; return `<tr><th scope="row">${y}</th>${[v.reduce((a, b) => a + b) / v.length, Math.min(...v), Math.max(...v)].map((n) => `<td class="n">${money(n, 3)}</td>`).join('')}</tr>`; }).join('');
  };
  cur.onchange = load; $('amount').oninput = count; $('convert').onsubmit = (ev) => ev.preventDefault(); all('[name=way]').forEach((r) => { r.onchange = count; });
  all('.range button').forEach((b) => { b.onclick = () => { days = +b.dataset.days; all('.range button').forEach((o) => o.setAttribute('aria-pressed', o === b)); draw(); }; });
  addEventListener('resize', draw); load();
})();
