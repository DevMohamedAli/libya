"""python -X utf8 tests/test_all.py <folder for pictures>   Tests the data rules and opens every page in a browser."""
import functools, http.server, json, re, sqlite3, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
root, out = Path(__file__).parent.parent, Path(sys.argv[1]); out.mkdir(exist_ok=True)
sys.path.insert(0, str(root)); sys.dont_write_bytecode = True
import collect

# a source that answers with too little must not remove the good data
tmp = out / 'test.sqlite'; tmp.write_bytes((root / 'data/libya.sqlite').read_bytes()); collect.DB = tmp
count = lambda t: sqlite3.connect(tmp).execute(f'select count(*) from {t}').fetchone()[0]
before = {t: count(t) for t in ('price', 'product', 'rate', 'weather', 'facility', 'tariff', 'procedure')}
real = collect.get
for answer in (b'<html></html>', b'{}', b''):
    collect.get = lambda *a, answer=answer: answer
    assert collect.main([collect.prices, collect.rates, collect.weather, collect.health, collect.tariff, collect.procedures]) == ['prices', 'rates', 'weather', 'health', 'tariff', 'procedures']
assert before == {t: count(t) for t in before}, 'good data was lost'
slide = lambda d: f'<div class="swiper-slide"><span class="category-title-main">x</span><span class="date-badge">{d}</span><tr><td><span class="product-name">a</span></td><td>1</td><td>2</td><td>0%</td></tr>'.encode()
collect.get = lambda *a: slide('2099-01-01') * 100
assert collect.main([collect.prices]) == ['prices'], 'a date in the future was taken'
collect.get = real
print('data rules ok')


class Site(http.server.SimpleHTTPRequestHandler):  # serves public/ at /libya/ like GitHub Pages
    def translate_path(self, path): return super().translate_path(path.replace('/libya/', '/', 1))
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Site, directory=root / 'public')); threading.Thread(target=srv.serve_forever, daemon=True).start()
u = f'http://127.0.0.1:{srv.server_port}/libya/'
with sync_playwright() as p:
    b = p.chromium.launch()
    for scheme in ('light', 'dark'):
        for w, h in ((1280, 850), (768, 1000), (390, 844), (320, 700)):
            for s in ('', 'prices/', 'rates/', 'weather/', 'health/', 'services/', 'services/48/', 'services/45/', 'services/birth/', 'services/customs/', 'data/'):
                g = b.new_page(viewport={'width': w, 'height': h}, color_scheme=scheme); err = []
                g.on('pageerror', lambda e: err.append(str(e))); g.on('console', lambda m: err.append(m.text) if m.type == 'error' else None)
                g.goto(u + s); g.wait_for_load_state('networkidle')
                assert not err and g.evaluate('document.documentElement.scrollWidth') == w, (scheme, w, s, err, g.evaluate('document.documentElement.scrollWidth'))
                if w in (1280, 390) and (scheme == 'light' or s in ('', 'rates/')): g.screenshot(path=out / f'{scheme}-{w}-{s.strip("/").replace("/", "-") or "first"}.png', full_page=s not in ('health/', 'prices/'))
                g.close()
    print('pages ok')
    g = b.new_page(viewport={'width': 1280, 'height': 850}, timezone_id='Africa/Tripoli'); g.goto(u)
    for word, want in (('سكر', 'سكر'), ('دولار', 'الدولار الأمريكي'), ('جواز سفر', 'استخراج جواز سفر'), ('تاجورا', 'تاجوراء'), ('مصراته', 'مصراتة'), ('<img src=x>', 'ما لقينا')):
        g.fill('#all', word); g.wait_for_timeout(250); t = g.inner_text('#found'); assert want in t, (word, t); print(word, '->', t.split('\n')[0])
    g.screenshot(path=out / 'search.png')
    g.fill('#all', 'تاجوراء'); g.wait_for_timeout(200); g.locator('#found a', has_text='مستشفيات').first.click(); g.wait_for_timeout(400)
    assert g.locator('details[open]').count() == 1 and 'تاجوراء' in g.inner_text('details[open] summary'); g.screenshot(path=out / 'town.png')
    g.goto(u + 'prices/'); g.fill('#filter', 'زيت ذره'); names = g.locator('tbody tr:visible th').all_inner_texts(); print(names); assert names and all('زيت' in n and 'ذرة' in n for n in names); g.fill('#filter', 'ققق'); assert g.is_visible('#none')
    g.goto(u + 'weather/'); g.select_option('#city', 'سبها'); g.goto(u); assert g.input_value('#city') == 'سبها' and g.locator('.city:visible').count() == 1
    rates = {r['code']: r for r in json.loads((root / 'public/data/rates.json').read_text(encoding='utf-8'))['rates']}
    g.goto(u + 'rates/'); g.wait_for_selector('#chart svg'); g.fill('#amount', '٢٠٠'); assert f"{200 * rates['USD']['sell']:,.2f} د.ل" in g.inner_text('#result'), g.inner_text('#result')
    g.check('[value=buy]'); assert f"{200 * rates['USD']['buy']:,.2f} د.ل" in g.inner_text('#result')
    g.select_option('#cur', 'JPY'); g.wait_for_timeout(300); assert f"{2 * rates['JPY']['buy']:,.2f} د.ل" in g.inner_text('#result'), 'the unit of 100 yen'
    g.fill('#amount', 'abc'); assert 'بالأرقام' in g.inner_text('#result'); g.fill('#amount', '100'); g.select_option('#cur', 'USD')
    for d in ('31', '366', '9999'):
        g.click(f'[data-days="{d}"]'); x = g.locator('#chart svg').bounding_box(); g.mouse.move(x['x'] + x['width'] * .4, x['y'] + 100); g.wait_for_timeout(100); print(d, g.inner_text('.tip')); g.locator('#chart').screenshot(path=out / f'chart-{d}.png')
    g.focus('#chart svg'); a = g.inner_text('.tip'); g.keyboard.press('ArrowLeft'); assert a != g.inner_text('.tip')
    old = b.new_page(); old.clock.install(time='2027-02-01'); old.goto(u); assert 'عدّى عليها' in old.inner_text('.board'), 'old data must say so'
    for f in (root / 'public').rglob('index.html'):  # every link inside the site leads somewhere
        for a in re.findall(r'(?:href|src)="([^"#?]*)', f.read_text(encoding='utf-8')):
            if a and not a.startswith('http') and not a.endswith('../ar/'): x = f.parent / a; assert x.is_file() or (x / 'index.html').is_file(), (f, a)
    g.goto(u + 'services/48/'); g.locator('.check label').first.click(); assert 'جهزت 1 من 8' in g.inner_text('#left'); g.reload(); assert g.locator('.check :checked').count() == 1
    for word in ('تلفون', 'لابتوب', 'سيارات', 'عطر', 'بطاريه', '851713', 'ثلاجة', 'احذية'):
        g.goto(u + 'services/customs/'); g.fill('#item', word); g.wait_for_selector('#items li'); print(word, '->', g.locator('#items li').all_inner_texts()[:3])
    g.fill('#item', '851713'); g.wait_for_timeout(200); g.locator('#items button').first.click(); usd = rates['USD']['sell']
    assert f"{1000 * usd * .05:,.2f} د.ل" in g.inner_text('#owed'); g.fill('#ship', '٢٠٠'); assert f"{1200 * usd * .05:,.2f}" in g.inner_text('#owed'); g.screenshot(path=out / 'customs.png')
    g.check('#arab'); assert 'معفى' in g.inner_text('#owed'); g.fill('#item', '220300'); g.wait_for_timeout(200); g.locator('#items button').first.click(); assert 'ممنوع' in g.inner_text('#owed')
    g.set_viewport_size({'width': 390, 'height': 844}); g.uncheck('#arab'); g.fill('#item', 'تلفون'); g.wait_for_timeout(200); g.screenshot(path=out / 'customs-list.png'); g.locator('#items button').first.click(); g.wait_for_timeout(200); g.screenshot(path=out / 'customs-phone.png')
    off = b.new_context(java_script_enabled=False).new_page(); off.goto(u + 'prices/'); assert off.locator('tbody tr').count() > 100
    print('use ok')
