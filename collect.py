"""Collects public Libyan data into data/libya.sqlite. Python standard library only.

python collect.py          prices, exchange rates, weather, link check
python collect.py --full   also the health lists, the government procedures, the customs tariff 
                           from the open data portal and the exchange rates since 2020

Only pages and files that are published for everyone are read. A source that fails, or answers with too
little, changes nothing: the last good data stays and the failure is written in the table "run"."""
import datetime as dt, html, io, json, re, sqlite3, sys, time, urllib.error, urllib.parse, urllib.request, xml.etree.ElementTree as ET, zipfile
from pathlib import Path

HERE = Path(__file__).parent
DB = HERE / 'data/libya.sqlite'
TODAY = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=2)).date()  # Libya is UTC+2 all year
PRICES = 'https://lpi.ltnet.gov.ly/'
RATES = 'https://cbl.gov.ly/currency-exchange-rates/'
OPEN = 'https://opendata.gia.gov.ly/dashboard/api/3/action/package_show?id='
WEATHER = 'https://api.open-meteo.com/v1/forecast'
STEPS = 'https://ejraat.gov.ly/api/procedure/'  # the public data behind the pages the portal offers for embedding
TARIFF = 'https://customs.gov.ly/wp-content/uploads/2023/12/التعريفة-الجمركية-.2022-.xlsx'

SCHEMA = '''
create table if not exists product(id integer primary key, section text, name text, company text, unit text, unique(name, company, unit));
create table if not exists price(product integer references product, day text, price real, change real, primary key(product, day)) without rowid;
create table if not exists currency(id integer primary key, name text unique, unit text);
create table if not exists rate(day text, currency integer references currency, mid real, sell real, buy real, primary key(day, currency)) without rowid;
create table if not exists facility(municipality text, kind text, name text, primary key(municipality, kind, name)) without rowid;
create table if not exists weather(city text, day text, high real, low real, rain integer, code integer, primary key(city, day)) without rowid;
create table if not exists procedure(id integer primary key, section text, name text, details text);
create table if not exists tariff(code text primary key, name text, duty real, arab_duty real) without rowid;
create table if not exists link(url text primary key, works integer, checked text) without rowid;
create table if not exists run(source text primary key, last_try text, last_good text, rows integer, error text) without rowid;
'''
CITIES = {'طرابلس': (32.89, 13.18), 'بنغازي': (32.12, 20.07), 'مصراتة': (32.38, 15.09), 'سبها': (27.04, 14.43), 'الزاوية': (32.76, 12.73),
          'البيضاء': (32.76, 21.75), 'طبرق': (32.08, 23.96), 'درنة': (32.77, 22.64), 'زليتن': (32.47, 14.57), 'الخمس': (32.65, 14.26),
          'سرت': (31.21, 16.59), 'اجدابيا': (30.76, 20.23), 'غريان': (32.17, 13.02), 'ترهونة': (32.43, 13.63), 'صبراتة': (32.79, 12.48),
          'زوارة': (32.93, 12.08), 'نالوت': (31.87, 10.98), 'غدامس': (30.13, 9.50), 'الكفرة': (24.18, 23.31), 'مرزق': (25.92, 13.92),
          'أوباري': (26.59, 12.77), 'غات': (24.96, 10.18), 'بني وليد': (31.76, 13.99), 'المرج': (32.49, 20.83)}


def get(url, data=None):
    req = urllib.request.Request(urllib.parse.quote(url, safe=':/%?=&,+#'), data, {'User-Agent': 'Mozilla/5.0 (compatible; libya-public-data/1.0)'})
    for wait in (5, 20, None):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code < 500 or wait is None:
                raise
        except OSError:
            if wait is None:
                raise
        time.sleep(wait)


def text(s):
    s = re.sub(r'[‎‏‪-‮ـ]', '', html.unescape(re.sub(r'<[^>]+>', '', str(s or ''))))
    return re.sub(r'\s+', ' ', s).strip()


def number(s):
    return float(re.search(r'\d+(?:\.\d+)?', text(s).replace(',', ''))[0])


def day(s):
    d = dt.date.fromisoformat(re.search(r'\d{4}-\d\d-\d\d', s)[0])
    if d > TODAY + dt.timedelta(days=1):
        raise ValueError(f'a date in the future: {d}')
    return d.isoformat()


# ---- daily ----
def prices(db):
    page, n = get(PRICES).decode('utf-8'), 0
    for slide in page.split('<div class="swiper-slide">')[1:]:
        section, when = text(re.search(r'category-title-main">(.*?)<', slide)[1]), day(re.search(r'date-badge">(.*?)</span>', slide, re.S)[1])
        for row in re.findall(r'<tr>(.*?)</tr>', slide, re.S):
            name = re.search(r'product-name">(.*?)</span>', row, re.S)
            if not name:
                continue
            company = text((re.search(r'product-company">(.*?)</span>', row, re.S) or ['', ''])[1])
            unit, price, change = re.findall(r'<td>(.*?)</td>', row, re.S)[1:4]
            sign = -1 if 'trend-down' in change else 1 if 'trend-up' in change else 0
            key = (text(name[1]), company, text(unit))
            db.execute('insert into product(section, name, company, unit) values(?,?,?,?) on conflict do update set section=excluded.section', (section, *key))
            pid = db.execute('select id from product where (name, company, unit)=(?,?,?)', key).fetchone()[0]
            db.execute('insert or replace into price values(?,?,?,?)', (pid, when, number(price), sign * number(change)))
            n += 1
    return n, 80


def rate_rows(page):
    table = page[page.index('id="currency-table"'):]
    for row in re.findall(r'<tr>(.*?)</tr>', table[:table.index('</table>')], re.S):
        c = [text(re.sub(r'<span.*?</span>', '', x, flags=re.S)) for x in re.findall(r'<td.*?</td>', row, re.S)]
        if len(c) == 6:
            yield c


def save_rates(db, rows):
    n, ids = 0, {}
    for when, currency, unit, mid, sell, buy in rows:
        if currency not in ids:
            db.execute('insert into currency(name, unit) values(?,?) on conflict do nothing', (currency, unit))
            ids[currency] = db.execute('select id from currency where name=?', (currency,)).fetchone()[0]
        db.execute('insert or replace into rate values(?,?,?,?,?)', (day(when), ids[currency], number(mid), number(sell), number(buy)))
        n += 1
    return n


def period(a, b):  # the same date search the bank offers to every visitor
    return rate_rows(get(RATES, urllib.parse.urlencode({'pub_date': f'{a} - {b}'}).encode()).decode('utf-8'))


def rates(db):
    return save_rates(db, period(TODAY - dt.timedelta(days=10), TODAY)), 10


def weather(db):
    q = {'latitude': ','.join(str(v[0]) for v in CITIES.values()), 'longitude': ','.join(str(v[1]) for v in CITIES.values()), 'timezone': 'Africa/Tripoli',
         'daily': 'temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code', 'forecast_days': 7}
    rows = [(city, *r) for city, place in zip(CITIES, json.loads(get(WEATHER + '?' + urllib.parse.urlencode(q)))) for r in zip(*place['daily'].values())]
    if len(rows) >= 100:
        db.execute('delete from weather')
    db.executemany('insert into weather values(?,?,?,?,?,?)', rows)
    return len(rows), 100


def links(db):
    urls = [l['url'] for g in json.loads((HERE / 'links.json').read_text(encoding='utf-8')) for l in g['links']]
    for u in urls:
        try:
            get(u)
            ok = 1
        except Exception:
            ok = 0
        db.execute('insert or replace into link values(?,?,?)', (u, ok, TODAY.isoformat()))
    db.execute(f'delete from link where url not in ({",".join("?" * len(urls))})', urls)
    return len(urls), 1


# ---- open data portal ----
def sheet(data):
    """Rows of the first sheet of an .xlsx file, as lists in column order."""
    z, ns = zipfile.ZipFile(io.BytesIO(data)), '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
    words = [''.join(t.text or '' for t in s.iter(ns + 't')) for s in ET.fromstring(z.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in z.namelist() else []
    first = min((n for n in z.namelist() if re.fullmatch(r'xl/worksheets/sheet\d+\.xml', n)), key=lambda n: int(re.search(r'\d+', n)[0]))
    for row in ET.fromstring(z.read(first)).iter(ns + 'row'):
        out = {}
        for c in row:
            col = 0
            for ch in re.match('[A-Z]+', c.get('r'))[0]:
                col = col * 26 + ord(ch) - 64
            v = c.find(ns + 'v')
            out[col] = words[int(v.text)] if c.get('t') == 's' else ''.join(t.text or '' for t in c.iter(ns + 't')) if c.get('t') == 'inlineStr' else v.text if v is not None else ''
        yield [text(out.get(i)) for i in range(1, 9)]


def dataset(name):
    found = json.loads(get(OPEN + name))['result']
    return [sheet(get(r['url'])) for r in found['resources'] if r['format'].upper() == 'XLSX']


def plain(s):  # one spelling for names the files write in different ways
    s = re.sub('[أإآ]', 'ا', text(s)).replace('ة', 'ه').replace('ى', 'ي')
    return re.sub(r'[^\w]', '', s)


ALIAS = {'المركز الصحي الجغبوب': 'الجغبوب', 'وادي البوينيس': 'وادي البوانيس', 'قصر خيار': 'قصر الأخيار', 'سوق الخمس - امسيحل': 'سوق الخميس', 'ادري': 'ادري الشاطئ',
         'مصراته': 'مصراتة', 'البريقه': 'البريقة', 'مسلاته': 'مسلاتة', 'اسبيعه': 'اسبيعة', 'وادي عتبه': 'وادي عتبة', 'امساعد': 'أمساعد', 'القره بولي': 'القره بوللي', 'زواره': 'زوارة', 'جنوب الجبل الأخضر)تاكنس(': 'جنوب الجبل الأخضر (تاكنس)'}
KINDS = (('وحده', 'وحدات صحية'), ('مركزالرعايهالصحيه', 'مراكز صحية'), ('مركزرعايه', 'مراكز صحية'), ('العياده', 'عيادات مجمعة'), ('السكر', 'علاج السكر'), ('سكر', 'علاج السكر'), ('سنان', 'أسنان'), ('طبيعي', 'علاج طبيعي'))


def health(db):
    rows, names = [], {}

    def town(s):
        s = {plain(k): v for k, v in ALIAS.items()}.get(plain(s), s)
        return names.setdefault(plain(s), s)
    for r in dataset('admain33')[0]:  # municipality, kind, name
        if r[2] and r[0] != 'أسم البلدية':
            k = plain(r[1])
            rows.append((town(r[0]) if r[0] else 'بلدية غير مكتوبة في القائمة', 'أسنان' if 'سنان' in k else next((v for w, v in KINDS if w in k), 'مراكز متخصصة'), r[2]))
    for r in dataset('admain22')[0]:  # number, region, name, code, municipality
        if r[0].isdigit():
            rows.append((town(r[4]), 'مستشفيات', re.sub(r'\s*[–_]\s*', ' - ', r[2])))
    for r in dataset('admain23')[0]:  # number, municipality
        if r[0].isdigit():
            rows.append((town(r[1]), 'غسيل الكلى', 'خدمة غسيل الكلى متوفرة في البلدية'))
    for r in dataset('admain26')[0]:  # number, name
        if r[0].isdigit():
            rows += [('', 'مصارف الدم', 'مصرف الدم المركزي ' + n.strip()) for n in r[1].split('مصرف الدم المركزي') if n.strip()]
    if len(rows) >= 1400:
        db.execute('delete from facility')
    db.executemany('insert or ignore into facility values(?,?,?)', rows)
    return len(rows), 1400


def procedures(db):
    menu, rows = get('https://ejraat.gov.ly/procedure/48?l=ar').decode('utf-8'), []
    ask = lambda i, what: json.loads(get(f'{STEPS}{i}/{what}?l=ar') or b'[]') or []
    for i in sorted({int(x) for x in re.findall(r'href="/procedure/(\d+)\?l=ar"', menu)}):
        try:
            path = [text(x['Name']) for x in ask(i, 'breadcrumb')]
            steps = [{'id': s['Id'], 'name': text(s['Name']), 'optional': s['IsOptional'], 'papers': [], 'where': ''} for b in ask(i, 'blocksteps') for s in b['Steps']]
            by, bring = {s['id']: s for s in steps}, []
            for r in ask(i, 'requirements'):
                if r['RequirementType'] == 1 and text(r['RequirementName']) not in bring:  # 2 = a paper you get in an earlier step
                    bring.append(text(r['RequirementName']))
                for u in r['UsageIndexes']:
                    if u['Id'] in by and text(r['RequirementName']) not in by[u['Id']]['papers']:
                        by[u['Id']]['papers'].append(text(r['RequirementName']))
            for r in ask(i, 'institutions'):
                for u in r['UsageIndexes']:
                    if u['Id'] in by:
                        by[u['Id']]['where'] = text(r['Name'])
            costs = [{'amount': c['Value'], 'unit': c['Unit'], 'per': text(c['Parameter']), 'note': text(c['Comments'])} for c in ask(i, 'costs') if c['Value'] and not c['IsSeparator']]
            days, gives = (ask(i, 'timeframe') or {}).get('Days') or {}, [text(r['Name']) for r in ask(i, 'results')]
        except Exception as e:  # one broken procedure in the portal must not stop the others
            print('     procedure', i, type(e).__name__, e)
            continue
        if path and steps and re.search('[ء-ي]', path[-1]) and not re.search(r'مقترح|تجريب|\d\d-\d\d', path[-1]):
            rows.append((i, ' / '.join(path[:-1]), path[-1], json.dumps({'steps': steps, 'bring': bring, 'costs': costs, 'days': [days.get('Min'), days.get('Max')], 'gives': gives}, ensure_ascii=False)))
        time.sleep(.5)
    if len(rows) >= 15:
        db.execute('delete from procedure')
    db.executemany('insert into procedure values(?,?,?,?)', rows)
    return len(rows), 15


def tariff(db):
    """A sub-item such as "-- others" gets the names of its heading and group too, with | between them. duty is null when the import is forbidden."""
    def duty(s):
        return 0 if 'معفا' in s else None if 'ممنوع' in s else float(s.replace('%', '')) / (100 if '%' in s else 1)
    rows, head, levels = {}, '', {}
    for r in sheet(get(TARIFF)):
        code, name, a, b = r[1], r[2] or r[1], r[3], r[4]
        depth = len(re.match(r'[\s\-–]*', name)[0].replace(' ', '').replace('–', '-'))
        short = re.sub(r'^[\s\-–]+|[\s:؛]+$', '', name)
        if re.fullmatch(r'\d{5,6}\.\d{4,}', code):  # Excel keeps 330300.4 as 330300.40000000002
            code = f'{float(code):.2f}'.rstrip('0')
        if re.fullmatch(r'\d\d\.\d\d', r[0]):
            head, levels = '' if a else short, {}
        if re.fullmatch(r'\d{5,6}(\.\d+)?', code) and a:
            code = code.split('.')[0].zfill(6) + (code[code.index('.'):] if '.' in code else '')
            levels = {k: v for k, v in levels.items() if k < depth}
            rows[code.removesuffix('.00')] = (' | '.join(dict.fromkeys(x.strip(' .') for x in [head, *levels.values(), short] if x)), duty(a), duty(b) if b else None)
        elif short and not code.strip().isdigit():
            levels = {k: v for k, v in levels.items() if k < depth} | {depth: short}
    if len(rows) >= 5000:
        db.execute('delete from tariff')
    db.executemany('insert or replace into tariff values(?,?,?,?)', [(k, *v) for k, v in rows.items()])
    return len(rows), 5000


def old_rates(db):
    n = 0
    for name in ('k-assed', '1k-assed', 'kaseed', '2023', '2024'):  # one file for each year, 2020 to 2024
        for rows in dataset(name):
            n += save_rates(db, ([re.sub(r'^[^:]*: ', '', c) for c in r[:6]] for r in rows if re.search(r'\d{4}-\d\d-\d\d', r[0])))
    a = dt.date(2025, 1, 1)
    while a < TODAY:
        n += save_rates(db, period(a, a + dt.timedelta(days=89)))
        a += dt.timedelta(days=90)
        time.sleep(2)
    return n, 20000


def main(jobs):
    DB.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(DB)
    db.executescript(SCHEMA)
    failed = []
    for job in jobs:
        now = dt.datetime.now(dt.timezone.utc).isoformat(timespec='minutes')
        try:
            n, least = job(db)
            if n < least:
                raise ValueError(f'{n} rows, at least {least} expected')
            db.execute('insert or replace into run values(?,?,?,?,null)', (job.__name__, now, now, n))
            print('ok  ', job.__name__, n)
        except Exception as e:
            db.rollback()
            db.execute('insert into run values(?,?,null,0,?) on conflict do update set last_try=excluded.last_try, error=excluded.error', (job.__name__, now, f'{type(e).__name__}: {e}'[:200]))
            failed.append(job.__name__)
            print('FAIL', job.__name__, e)
        db.commit()
    db.close()
    return failed


if __name__ == '__main__':
    only = [globals()[a] for a in sys.argv[1:] if a in ('health', 'procedures', 'tariff', 'old_rates')]  # python collect.py old_rates
    daily = [prices, rates, weather, links]
    if only:
        sys.exit(len(main(only)))
    bad = main([health, procedures, tariff, old_rates] + daily if '--full' in sys.argv else daily)
    sys.exit(len(bad) == len(daily))  # red only when nothing worked
