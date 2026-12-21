"""Builds the pages and the JSON files in public/ from data/libya.sqlite. Python standard library only."""
import html, json, re, shutil, sqlite3, statistics
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote
from collect import CITIES, plain

HERE, OUT = Path(__file__).parent, Path(__file__).parent / 'public'
URL = 'https://devmohamedali.github.io/libya/'
db = sqlite3.connect(HERE / 'data/libya.sqlite')
q = lambda s, *a: db.execute(s, a).fetchall()
e = lambda s: html.escape(str(s), quote=True)
MONTHS = 'يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر'.split()
DAYS = 'الاثنين الثلاثاء الأربعاء الخميس الجمعة السبت الأحد'.split()
PAGES = {'services': 'خدمات', 'prices': 'الأسعار', 'rates': 'الصرف', 'weather': 'الطقس', 'health': 'الصحة', 'data': 'البيانات'}
CODES = {'الدولار الأمريكي': 'USD', 'اليورو': 'EUR', 'الجنيه الاسترليني': 'GBP', 'الدينار التونسي': 'TND', 'الليرة التركية': 'TRY', 'الدرهم الاماراتي': 'AED', 'الريال السعودي': 'SAR',
         'الايوان الصيني': 'CNY', 'الدولار الكندي': 'CAD', 'الدولار الاسترالي': 'AUD', 'الفرنك السويسري': 'CHF', 'الدينار الجزائري': 'DZD', 'الدرهم المغربي': 'MAD', 'الين الياباني': 'JPY',
         'الروبل الروسي': 'RUB', 'الكرونر السويدي': 'SEK', 'الكرونر النرويجي': 'NOK', 'الكرونر الدنمركي': 'DKK', 'فرنك افريقي': 'XOF', 'اوقية موريتانية': 'MRU'}
SKY = {0: 'صافي', 1: 'صافي تقريبًا', 2: 'غيوم خفيفة', 3: 'مغيّم', 45: 'ضباب', 48: 'ضباب', 51: 'رذاذ', 53: 'رذاذ', 55: 'رذاذ', 61: 'مطر خفيف', 63: 'مطر', 65: 'مطر قوي',
       71: 'ثلج', 73: 'ثلج', 75: 'ثلج', 80: 'زخات مطر', 81: 'زخات مطر', 82: 'زخات قوية', 95: 'رعد ومطر', 96: 'رعد وبرد', 99: 'رعد وبرد'}


def sky(code, rain):  # a rain code with a small chance of rain only means clouds
    return SKY[3] if code > 50 and (rain or 0) < 20 else SKY.get(code, '') + (f'، احتمال المطر {rain}%' if (rain or 0) >= 20 else '')


def when(d, week=False):
    d = date.fromisoformat(d)
    return (DAYS[d.weekday()] + ' ' if week else '') + f'{d.day} {MONTHS[d.month - 1]}' + ('' if week else f' {d.year}')


def num(x, n=2):
    return f'{x:,.{n}f}'.rstrip('0').rstrip('.') if n > 2 else f'{x:,.{n}f}'.replace('.00', '')


def page(slug, title, about, lead, body, day=None, source=''):
    up = '../' * (slug.count('/') + 1) if slug else ''
    nav = ''.join(f'<a href="{up}{s}/"{" aria-current=page" if s == slug.split("/")[0] else ""}>{n}</a>' for s, n in PAGES.items())
    fresh = f'<p class="day" data-day="{day}">بيانات {when(day)}</p>' if day else ''
    text = f'''<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | ليبيا في مكان واحد</title><meta name="description" content="{e(about)}">
<link rel="canonical" href="{URL}{slug + '/' if slug else ''}"><link rel="icon" href="{up}favicon.svg" type="image/svg+xml">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(about)}"><meta property="og:image" content="{URL}share.png"><meta property="og:locale" content="ar_LY">
<meta name="theme-color" content="#0c1838"><link rel="preload" href="{up}fonts/plexar4.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="{up}style.css"></head>
<body data-up="{up}"><a class="skip" href="#main">تجاوز للمحتوى</a>
<header><div class="wide"><a class="home" href="{up or './'}"><svg viewBox="5 6 22 20" aria-hidden="true"><path d="M6 25 16 7l10 18h-5.5L16 16.5 11.500 25z"/></svg>ليبيا في مكان واحد</a><nav aria-label="الأقسام">{nav}</nav></div></header>
<main id="main" class="wide"><h1>{e(title)}</h1><p class="lead">{lead}</p>{fresh}
{body}
{f'<p class="source">{source}</p>' if source else ''}</main>
<footer><div class="wide"><p>مشروع شخصي متاع <a href="{up}../ar/">محمد أبوحصان</a>، مش موقع حكومي. لو رقم مهم ليك، تأكد منه في المصدر الرسمي.</p><p><a href="https://wa.me/218918326171">لقيت غلط؟ ابعثلي على الواتساب</a></p></div></footer>
<script src="{up}app.js" defer></script></body></html>'''
    (OUT / slug).mkdir(parents=True, exist_ok=True)
    (OUT / slug / 'index.html').write_text(text, encoding='utf-8', newline='\n')


def save(path, data):
    f = OUT / 'data' / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')


shutil.rmtree(OUT, ignore_errors=True)
shutil.copytree(HERE / 'assets', OUT)
find = []  # everything the search box on the first page knows: name, place, address
change = lambda c: f'<span class="up">زاد {num(c)}%</span>' if c > 0 else f'<span class="down">نقص {num(-c)}%</span>' if c < 0 else '<span class="same">ثابت</span>'

# ---- prices ----
p_day = q('select max(day) from price')[0][0]
goods = q('select section, name, company, unit, price, change from price join product on id=product where day=?', p_day)
ORDER = ['السلع الغذائية الأساسية', 'ألبان ومشتقاتها', 'اللحوم والدواجن والبيض', 'الخضروات', 'الفواكه', 'الإسمنت', 'حديد التسليح', 'الحبوب', 'الأعلاف']
sections = sorted({g[0] for g in goods}, key=lambda s: ORDER.index(s) if s in ORDER else 99)
row = lambda g: f'<tr data-q="{plain(g[1] + g[2])}"><th scope="row">{e(g[1])}<small>{e("، ".join(x for x in (g[2], g[3]) if x))}</small></th><td class="n">{num(g[4])} <small>د.ل</small></td><td>{change(g[5])}</td></tr>'
body = '<label class="find">دوّر على سلعة<input type="search" id="filter" autocomplete="off" placeholder="زيت، سكر، إسمنت"></label><p id="none" hidden>ما لقيناش سلعة بالاسم هذا. جرّب كلمة أقصر.</p>'
for i, s in enumerate(sections):
    body += f'<section class="block" id="s{i}"><h2>{e(s)}</h2><table><thead><tr><th scope="col">السلعة</th><th scope="col" class="n">السعر</th><th scope="col">التغير اليومي</th></tr></thead><tbody>' + ''.join(row(g) for g in goods if g[0] == s) + '</tbody></table></section>'
find += [(f'{g[1]} {g[2]}'.strip(), f'{num(g[4])} د.ل، {g[3]}', 'prices/?q=' + quote(g[1])) for g in goods]
ups, downs = sum(g[5] > 0 for g in goods), sum(g[5] < 0 for g in goods)
page('prices', 'أسعار السلع في ليبيا', f'أسعار {len(goods)} سلعة في السوق الليبي: مواد غذائية، خضرة، لحوم، إسمنت وحديد. تتحدث كل يوم.',
     f'{len(goods)} سلعة. في آخر نشرة: {ups} زاد سعرها، و{downs} نقص، والباقي ثابت.', body, p_day,
     'المصدر: <a href="https://lpi.ltnet.gov.ly/">نشرة الأسعار المحلية</a>، شبكة ليبيا للتجارة. هذي متوسطات سعر القطاعي، والسعر في محل قريب منك يقدر يختلف.')
save('prices.json', {'day': p_day, 'source': 'https://lpi.ltnet.gov.ly/', 'currency': 'LYD', 'prices': [dict(zip(('section', 'name', 'company', 'unit', 'price', 'change_percent'), g)) for g in goods]})

# ---- exchange rates ----
r_day = q('select max(day) from rate')[0][0]
now = {n: r for n, *r in q('select name, unit, mid, sell, buy from rate join currency on id=currency where day=?', r_day)}
names = [n for n in CODES if n in now] + [n for n in now if n not in CODES]
per = lambda unit: int((re.search(r'\d+', unit) or ['1'])[0])


def history(name):
    """Daily middle rate. A value more than half away from its neighbours is a typing mistake in the source and is left out of the chart."""
    r = q('select day, mid from rate join currency on id=currency where name=? order by day', name)
    return [x for i, x in enumerate(r) if abs(x[1] / statistics.median(v for _, v in r[max(0, i - 3):i + 4]) - 1) < .5]


for n in names:
    if n in CODES:
        save(f'rates/{CODES[n]}.json', history(n))
save('rates.json', {'day': r_day, 'source': 'https://cbl.gov.ly/currency-exchange-rates/', 'rates': [{'code': CODES.get(n), 'name': n, 'unit': now[n][0], 'middle': now[n][1], 'sell': now[n][2], 'buy': now[n][3]} for n in names]})
options = ''.join(f'<option value="{CODES[n]}" data-sell="{now[n][2]}" data-buy="{now[n][3]}" data-per="{per(now[n][0])}">{e(n)}</option>' for n in names if n in CODES)
usd = history('الدولار الأمريكي')
table = ''.join(f'<tr><th scope="row">{e(n)}<small>{e(now[n][0])}</small></th><td class="n">{num(now[n][2], 4)}</td><td class="n">{num(now[n][3], 4)}</td></tr>' for n in names)
find += [(n, f'{num(now[n][2], 4)} د.ل', 'rates/#' + CODES.get(n, '')) for n in names]
page('rates', 'سعر الصرف الرسمي', f'سعر الدولار واليورو و{len(names) - 2} عملة ثانية مقابل الدينار الليبي من مصرف ليبيا المركزي، مع حاسبة وأرشيف من 2020.',
     f'الدولار اليوم <b>{num(now["الدولار الأمريكي"][2], 4)}</b> دينار بيع و<b>{num(now["الدولار الأمريكي"][3], 4)}</b> شراء.',
     f'''<form class="convert" id="convert"><label>المبلغ<input id="amount" inputmode="decimal" value="100" autocomplete="off"></label><label>العملة<select id="cur">{options}</select></label>
<fieldset><legend>شن تبي تدير؟</legend><label><input type="radio" name="way" value="sell" checked>نشري العملة</label><label><input type="radio" name="way" value="buy">نبيع العملة</label></fieldset><output id="result" for="amount cur"></output></form>
<section class="block"><h2 id="chartT">الدولار الأمريكي مقابل الدينار</h2><div class="range" role="group" aria-label="الفترة"><button data-days="31">شهر</button><button data-days="366">سنة</button><button data-days="9999" aria-pressed="true">من 2020</button></div>
<div class="chart" id="chart" dir="ltr"></div><table id="years"><caption>متوسط كل سنة</caption><thead><tr><th scope="col">السنة</th><th scope="col" class="n">المتوسط</th><th scope="col" class="n">أقل سعر</th><th scope="col" class="n">أعلى سعر</th></tr></thead><tbody></tbody></table></section>
<section class="block"><h2>كل العملات</h2><table><thead><tr><th scope="col">العملة</th><th scope="col" class="n">بيع</th><th scope="col" class="n">شراء</th></tr></thead><tbody>{table}</tbody></table></section>''', r_day,
     'المصدر: <a href="https://cbl.gov.ly/currency-exchange-rates/">مصرف ليبيا المركزي</a>، وملفاته في منصة البيانات المفتوحة للسنين من 2020 لـ2024. هذا السعر الرسمي: ما فيهش ضريبة ولا عمولة المصرف، وما هوش سعر السوق الموازي.')

# ---- weather ----
w_day = q('select min(day) from weather')[0][0]
cities = [c for c in CITIES if q('select 1 from weather where city=?', c)]
days = {c: q('select day, high, low, rain, code from weather where city=? order by day', c) for c in cities}
city = lambda c: ''.join(f'<li><b>{when(d, True)}</b><span class="t">{round(h)}° <small>{round(l)}°</small></span><span>{sky(k, r)}</span></li>' for d, h, l, r, k in days[c])
body = '<label class="find">المدينة<select id="city">' + ''.join(f'<option>{c}</option>' for c in cities) + '</select></label>' + ''.join(f'<section class="block city" data-city="{c}"><h2>{c}</h2><ol class="week">{city(c)}</ol></section>' for c in cities)
find += [('طقس ' + c, f'{round(days[c][0][1])}°، {sky(days[c][0][4], days[c][0][3])}', 'weather/?city=' + quote(c)) for c in cities]
page('weather', 'الطقس في ليبيا', f'توقعات الطقس لسبعة أيام في {len(cities)} مدينة ليبية.', f'سبعة أيام في {len(cities)} مدينة. اختار مدينتك مرة، والصفحة تتذكرها.', body, w_day,
     'المصدر: <a href="https://open-meteo.com/">Open-Meteo</a>، برخصة CC BY 4.0. هذي توقعات، والتحذيرات الرسمية تجي من المركز الوطني للأرصاد الجوية.')
save('weather.json', {'day': w_day, 'source': 'https://open-meteo.com/', 'cities': {c: [dict(zip(('day', 'high', 'low', 'rain_percent', 'weather_code'), x)) for x in v] for c, v in days.items()}})

# ---- health ----
KINDS = ['مستشفيات', 'غسيل الكلى', 'عيادات مجمعة', 'مراكز متخصصة', 'علاج السكر', 'علاج طبيعي', 'أسنان', 'مراكز صحية', 'وحدات صحية']
places = {}
for m, k, n in q("select * from facility where municipality<>'' order by municipality, name"):
    places.setdefault(m, {}).setdefault(k, []).append(n)
blood = [n.replace('مصرف الدم المركزي ', '').strip() for n, in q("select name from facility where kind='مصارف الدم'")]
where = lambda s, t: f'<a href="https://www.google.com/maps/search/?api=1&amp;query={quote(s + " ليبيا")}">{e(t)}</a>'
body = f'<section class="block"><h2>مصارف الدم</h2><p>{len(blood)} مصرف دم مركزي. اضغط على الاسم وشوفه في الخريطة.</p><ul class="flow">' + ''.join(f'<li>{where("مصرف الدم " + b, b)}</li>' for b in blood) + '</ul></section>'
body += '<section class="block"><h2>البلديات</h2><label class="find">اكتب اسم بلديتك أو اسم المستشفى<input type="search" id="filter" autocomplete="off" placeholder="تاجوراء"></label><p id="none" hidden>ما لقيناش الاسم هذا. جرّب تكتبه من غير «ال».</p>'
for m in sorted(places, key=plain):
    kinds = places[m]
    inner = ''
    for k in KINDS:
        if k == 'غسيل الكلى' and k in kinds:
            inner += '<p class="yes">غسيل الكلى متوفر في البلدية.</p>'
        elif k in kinds:
            inner += f'<h3>{k} <small>{len(kinds[k])}</small></h3><ul>' + ''.join(f'<li>{where(n + " " + m, n) if k == "مستشفيات" else e(n)}</li>' for n in kinds[k]) + '</ul>'
    total = sum(len(v) for k, v in kinds.items() if k != 'غسيل الكلى')
    body += f'<details id="{e(m.replace(" ", "-"))}" data-q="{plain(m)} {" ".join(plain(n) for v in kinds.values() for n in v)}"><summary>{e(m)}<small>{total} مرفق{"، غسيل كلى" if "غسيل الكلى" in kinds else ""}</small></summary>{inner}</details>'
    find.append((f'مستشفيات ومراكز صحية في {m}', f'{total} مرفق', 'health/?q=' + quote(m)))
body += '</section>'
find += [('مصرف الدم ' + b, 'مصارف الدم', 'health/') for b in blood]
page('health', 'وين تتعالج', f'المستشفيات والمراكز الصحية العامة في {len(places)} بلدية ليبية، ومصارف الدم ومراكز غسيل الكلى.',
     f'المستشفيات والمراكز الصحية العامة في {len(places)} بلدية، ومصارف الدم، ووين يتوفر غسيل الكلى.', body, None,
     'المصدر: مركز المعلومات والتوثيق الصحي، في <a href="https://opendata.gia.gov.ly/">منصة البيانات المفتوحة</a>، قوائم سنة 2025. القائمة ما تقولش المرفق فاتح اليوم ولا لا، فاسأل قبل ما تمشي.')
save('health.json', {'source': 'https://opendata.gia.gov.ly/', 'blood_banks': blood, 'municipalities': places})

# ---- government procedures: a page for each one, from the procedures portal ----
PORTAL = 'المصدر: <a href="https://ejraat.gov.ly/procedure/{}?l=ar">بوابة ليبيا للإجراءات الإدارية</a>. الرسوم والأوراق تقدر تتبدل، فاسأل الجهة قبل ما تمشي.'
procs = [(i, s, n.replace('غدائية', 'غذائية').replace(' ،', '،').replace('( ', '('), json.loads(d)) for i, s, n, d in q('select * from procedure where name not like ?', '%سابق%')]
count = lambda n, one, two, few, many: one if n == 1 else two if n == 2 else f'{n} {few}' if 3 <= n <= 10 else f'{n} {many}'
steps_n = lambda n: count(n, 'خطوة وحدة', 'خطوتين', 'خطوات', 'خطوة')


def takes(d):
    a, b = (max(1, round(x or 0)) for x in d['days'])
    if not d['days'][1]:
        return ''
    return 'يوم واحد' if b == 1 else f'من {a} لـ{count(b, "يوم", "يومين", "أيام", "يوم")}' if a != b else count(b, 'يوم', 'يومين', 'أيام', 'يوم')


def fees(d):  # a fee for each paper, or a percentage, cannot be added to the fixed ones
    return sum(c['amount'] for c in d['costs'] if c['unit'] == 'LYD' and not c['per']), any(c['per'] or c['unit'] != 'LYD' for c in d['costs'])


for i, section, name, d in procs:
    total, more = fees(d)
    facts = [('الرسوم', f'{num(total)} د.ل' + (' وفوقها رسوم ثانية' if more else '') if total else ''), ('المدة', takes(d)), ('الخطوات', steps_n(len(d['steps'])))]
    body = '<dl class="facts">' + ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in facts if v) + '</dl>'
    if d['bring']:
        body += f'<section class="block"><h2>جهّز أوراقك</h2><p class="note">علّم على كل ورقة جهزتها. القائمة تنحفظ في جهازك بس.</p><ul class="check" data-key="p{i}">' + ''.join(f'<li><label><input type="checkbox">{e(p)}</label></li>' for p in d['bring']) + '</ul><p id="left" aria-live="polite"></p></section>'
    body += '<section class="block"><h2>الخطوات</h2><ol class="steps">' + ''.join(f'<li><b>{e(s["name"])}</b>{"<small>اختيارية</small>" if s["optional"] else ""}<span>{e(s["where"])}</span></li>' for s in d['steps']) + '</ol></section>'
    if d['costs']:
        body += '<section class="block"><h2>الرسوم بالتفصيل</h2><table><tbody>' + ''.join(f'<tr><th scope="row">{e(c["note"] or "رسوم المعاملة")}{"<small>" + e(c["per"]) + "</small>" if c["per"] else ""}</th><td class="n">{num(c["amount"])} <small>{"د.ل" if c["unit"] == "LYD" else e(c["unit"])}</small></td></tr>' for c in d['costs']) + '</tbody></table></section>'
    page(f'services/{i}', name, f'{name} في ليبيا: الأوراق المطلوبة، والخطوات، والرسوم.', 'الأوراق والخطوات والرسوم، من غير ما تمشي تسأل.', body, None, PORTAL.format(i))
    find.append((name, 'الأوراق والخطوات والرسوم', f'services/{i}/'))
save('procedures.json', {'source': 'https://ejraat.gov.ly/', 'procedures': [{'id': i, 'section': s, 'name': n, **d} for i, s, n, d in procs]})

# ---- services of the Dawlati platform: what each one is, the request itself is made there ----
dawlati = json.loads((HERE / 'dawlati.json').read_text(encoding='utf-8'))
for s in dawlati:
    ask = s['kind'] == 'استعلام'
    steps = s.get('steps') or ['ادخل لحسابك في دولتي. لو ما عندكش حساب، افتح واحد، ومجاني.'] + (['اختار الشخص، ولا اكتب البيانات اللي يطلبها الاستعلام.', 'النتيجة تطلع في نفس الصفحة.'] if ask else ['اكتب بيانات الطلب خطوة بخطوة.', 'تابع الطلب من «طلباتي» لين يكمل.'])
    body = f'<p class="go"><a class="button" href="https://dawlati.gov.ly/services/{s["id"]}">{"استعلم" if ask else "قدّم الطلب"} في دولتي</a></p><section class="block"><h2>شن تحتاج</h2><ul class="check" data-key="{s["slug"]}"><li><label><input type="checkbox">رقمك الوطني</label></li><li><label><input type="checkbox">تلفون رقمه مسجل برقمك الوطني، يوصلك عليه رمز</label></li><li><label><input type="checkbox">حساب في منصة دولتي</label></li></ul><p id="left" aria-live="polite"></p></section><section class="block"><h2>الخطوات</h2><ol class="steps">' + ''.join(f'<li><b>{e(x)}</b></li>' for x in steps) + '</ol></section>'
    page(f'services/{s["slug"]}', s['name'], f'{s["name"]} أونلاين في ليبيا: شن تحتاج وكيف تقدم.', e(s['about']), body, None, f'الجهة: {e(s["by"])}. الطلب يتم في <a href="https://dawlati.gov.ly/">منصة دولتي</a> الرسمية، وما نطلبو منك رقمك الوطني ولا أي رمز هني.')
    find.append((s['name'], s['by'], f'services/{s["slug"]}/'))

# ---- customs tariff ----
goods_t, heads = [], {}
for code, name, duty, arab in q('select * from tariff order by code'):
    *parents, last = name.split(' | ')
    goods_t.append([code, last, [heads.setdefault(p, len(heads)) for p in parents], duty, arab])
(OUT / 'data').mkdir(exist_ok=True)
save('tariff.json', {'source': 'https://customs.gov.ly/legislation/tariff/', 'year': 2022, 'groups': list(heads), 'fields': ['code', 'name', 'groups', 'duty', 'arab_duty'], 'items': goods_t})
money_in = '<option value="LYD" data-rate="1">الدينار الليبي</option>' + ''.join(f'<option value="{CODES[n]}" data-rate="{now[n][2] / per(now[n][0])}"{" selected" if CODES[n] == "USD" else ""}>{e(n)}</option>' for n in names if n in CODES)
page('services/customs', 'حاسبة الجمارك', f'احسب ضريبة الجمارك على {len(goods_t):,} صنف مستورد لليبيا، حسب التعريفة الجمركية.', f'دوّر على الصنف من {len(goods_t):,} صنف في التعريفة، واكتب ثمنه.',
     f'''<div class="ask"><label for="item">شن بتجيب من برا؟</label><input type="search" id="item" autocomplete="off" placeholder="تلفون، لابتوب، 851713" aria-controls="items"><ul id="items" aria-live="polite"></ul></div>
<form class="convert duty" id="duty" hidden><p id="picked"></p><label>ثمن البضاعة<input id="worth" inputmode="decimal" value="1000" autocomplete="off"></label><label>العملة<select id="in">{money_in}</select></label><label>الشحن والتأمين<input id="ship" inputmode="decimal" value="0" autocomplete="off"></label>
<label class="wide"><input type="checkbox" id="arab">البضاعة من دولة عربية ومعاها شهادة منشأ</label><output id="owed" for="worth in ship arab"></output></form>
<noscript><p>الحاسبة تحتاج JavaScript. التعريفة كاملة في <a href="https://customs.gov.ly/legislation/tariff/">موقع مصلحة الجمارك</a>.</p></noscript>''', r_day,
     'المصدر: <a href="https://customs.gov.ly/legislation/tariff/">التعريفة الجمركية الليبية لسنة 2022</a>، مصلحة الجمارك، وسعر الصرف الرسمي اليوم. الحساب للضريبة الجمركية بس: ما فيهش رسوم الخدمات ولا التخليص ولا أي ضريبة ثانية. ولو صدر قرار بعد 2022 بدّل الفئة، ما تلقاهش هني. اسأل المخلّص قبل ما تشحن.')
find.append(('حاسبة الجمارك', 'ضريبة البضاعة المستوردة', 'services/customs/'))

# ---- all services, and the official links ----
groups, works = json.loads((HERE / 'links.json').read_text(encoding='utf-8')), dict(q('select url, works from link'))
checked = q('select max(checked) from link')[0][0]
line = lambda i, n, d: f'<li><a href="{i}/">{e(n)}</a><span>{"، ".join(x for x in (f"{num(fees(d)[0])} د.ل" if fees(d)[0] and not fees(d)[1] else "", takes(d)) if x)}</span><small>{steps_n(len(d["steps"]))}</small></li>'
kinds = [('وثائق وشغل', lambda i, s: i in (48, 50, 60, 61, 65)), ('معاشات أساسية', lambda i, s: 'المعاشات' in s), ('افتح محل', lambda i, s: 'نشاط فردي' in s), ('شركات وضرائب وتصدير', lambda i, s: True)]
body, left = '<section class="block"><h2>شهادات ومنح</h2><ul class="links">' + ''.join(f'<li><a href="{s["slug"]}/">{e(s["name"])}</a><span>{e(s["kind"])} من منصة دولتي</span><small>{e(s["by"])}</small></li>' for s in dawlati) + '</ul></section>', list(procs)
body += f'<section class="block"><h2>احسبها هني</h2><ul class="links"><li><a href="customs/">حاسبة الجمارك</a><span>ضريبة {len(goods_t):,} صنف</span><small>مصلحة الجمارك</small></li><li><a href="../rates/">حاسبة الصرف</a><span>{len(names)} عملة بالسعر الرسمي</span><small>مصرف ليبيا المركزي</small></li></ul></section>'
for title, mine in kinds:
    got = [p for p in left if mine(p[0], p[1])]
    left = [p for p in left if p not in got]
    body += f'<section class="block"><h2>{title}</h2><ul class="links">' + ''.join(line(i, n, d) for i, _, n, d in got) + '</ul></section>'
body += '<section class="block" id="sites"><h2>مواقع رسمية ثانية</h2>'
for g in groups:
    body += f'<h3>{e(g["title"])}</h3><ul class="links">' + ''.join(
        f'<li><a href="{e(l["url"])}">{e(l["name"])}</a><span>{e(l["what"])}</span><small>{e(l["by"])}{"" if works.get(l["url"], 1) else "، <b>ما ردّش في آخر فحص</b>"}</small></li>' for l in g['links']) + '</ul>'
    find += [(l['name'], l['by'], l['url']) for l in g['links']]
page('services', 'خدمات المواطن', f'{len(procs) + len(dawlati) + 2} خدمة: شهادات، جواز، بطاقة، معاشات، فتح محل، جمارك. الأوراق والخطوات والرسوم.',
     f'{len(procs) + len(dawlati) + 2} خدمة. الأوراق والخطوات والرسوم لكل وحدة، وحاسبات تشتغل هني.', body + '</section>', None, f'المعاملات من <a href="https://ejraat.gov.ly/">بوابة إجراءات</a>، والشهادات من <a href="https://dawlati.gov.ly/">منصة دولتي</a>. ما نطلبو منك رقم وطني ولا أي بيانات. نفحصو الروابط كل يوم، وآخر فحص كان {when(checked)}.')

# ---- data for developers ----
shutil.copy(HERE / 'data/libya.sqlite', OUT / 'data/libya.sqlite')
size = (OUT / 'data/libya.sqlite').stat().st_size / 1e6
files = [('libya.sqlite', f'كل شيء في قاعدة بيانات SQLite، {size:.1f} ميجا'), ('prices.json', 'أسعار آخر نشرة'), ('rates.json', 'آخر أسعار الصرف'), ('rates/USD.json', 'الدولار كل يوم من 2020. بدّل USD برمز عملة ثانية'), ('weather.json', 'طقس سبعة أيام'), ('health.json', 'المرافق الصحية ومصارف الدم'), ('procedures.json', 'المعاملات: الأوراق والخطوات والرسوم'), ('tariff.json', 'التعريفة الجمركية لسنة 2022')]
tables = [('product', 'السلع: القسم والاسم والشركة والوحدة'), ('price', 'سعر كل سلعة في كل يوم'), ('currency', 'العملات'), ('rate', 'سعر الصرف كل يوم'), ('facility', 'المرافق الصحية'), ('weather', 'آخر توقعات'), ('procedure', 'المعاملات الحكومية'), ('tariff', 'التعريفة الجمركية'), ('link', 'الروابط وآخر فحص'), ('run', 'آخر تحديث لكل مصدر')]
first = q('select min(day) from price')[0][0]
body = '<section class="block"><h2>الملفات</h2><ul class="links">' + ''.join(f'<li><a href="{f}" dir="ltr">{f}</a><span>{t}</span></li>' for f, t in files) + '</ul></section>'
body += f'<section class="block"><h2>مثال</h2><pre dir="ltr"><code>const r = await fetch("{URL}data/rates.json");\nconst { "{" } day, rates { "}" } = await r.json();\nconsole.log(day, rates.find(x =&gt; x.code === "USD").sell);</code></pre><p>ما فيش مفتاح ولا تسجيل. الملفات ثابتة، فخزّن نسخة عندك وما تطلبهاش أكثر من مرة في الساعة.</p></section>'
body += '<section class="block"><h2>جداول قاعدة البيانات</h2><table><thead><tr><th scope="col">الجدول</th><th scope="col">شن فيه</th><th scope="col" class="n">صفوف</th></tr></thead><tbody>' + ''.join(f'<tr><th scope="row" dir="ltr">{t}</th><td>{d}</td><td class="n">{q(f"select count(*) from {t}")[0][0]:,}</td></tr>' for t, d in tables) + '</tbody></table></section>'
body += f'<section class="block"><h2>قبل ما تستعملها</h2><ul class="notes"><li>البيانات ملك الجهات اللي نشرتها. اذكر المصدر الأصلي، ولو تبي تستعملها في شغل تجاري اسأل الجهة.</li><li>أرشيف أسعار السلع يبدا من {when(first)}، لأن النشرة تعرض اليوم الحالي بس.</li><li>سعر الصرف في القاعدة زي ما نشره المصدر. فيه كم قيمة مكتوبة غلط من المصدر، ونحّيناها من الرسم وخليناها في القاعدة.</li></ul></section>'
page('data', 'البيانات للمبرمجين', 'بيانات ليبية مفتوحة: أسعار السلع وسعر الصرف والمرافق الصحية، ملفات JSON وقاعدة بيانات SQLite من غير مفتاح ولا تسجيل.',
     'نفس البيانات اللي في الصفحات، ملفات JSON وقاعدة SQLite، من غير مفتاح ولا تسجيل.', body)
save('status.json', [dict(zip(('source', 'last_try', 'last_good', 'rows', 'error'), r)) for r in q('select * from run')])
save('search.json', find)

# ---- first page ----
movers = sorted((g for g in goods if g[5]), key=lambda g: -abs(g[5]))[:6]
year = date.fromisoformat(r_day) - timedelta(days=365)
before = min(usd, key=lambda x: abs((date.fromisoformat(x[0]) - year).days))[1]
diff = (usd[-1][1] / before - 1) * 100
quick = {'شهادة ميلاد': 'birth', 'الوضع العائلي': 'family', 'الجواز': '48', 'البطاقة الشخصية': '50', 'حاسبة الجمارك': 'customs', 'منحة الأبناء': 'children-grant', 'فتح محل': '11'}
short = lambda c: ''.join(f'<li><b>{when(d, True)}</b><span class="t">{round(h)}° <small>{round(l)}°</small></span><span>{sky(k, r).split("،")[0]}</span></li>' for d, h, l, r, k in days[c][:3])
body = f'''<div class="ask"><label for="all">دوّر على سلعة، ولا عملة، ولا بلدية، ولا خدمة</label><input type="search" id="all" autocomplete="off" placeholder="سكر" aria-controls="found"><ul id="found" aria-live="polite"></ul></div>
<div class="board"><section><h2><a href="rates/">الدولار، السعر الرسمي</a></h2><p class="big">{num(now["الدولار الأمريكي"][2], 3)} <small>د.ل بيع</small></p><p class="note">سعر مصرف ليبيا المركزي. سعر السوق الموازي أعلى منه بهلبا، وما نعرضوهش لأن ما عندهش مصدر رسمي.</p><p>{"زاد" if diff > 0 else "نقص"} {abs(diff):.1f}% في سنة. اليورو {num(now["اليورو"][2], 3)} والدينار التونسي {num(now["الدينار التونسي"][2], 3)}.</p><p class="day" data-day="{r_day}">{when(r_day)}</p></section>
<section><h2><a href="weather/">الطقس</a></h2><label class="find small">المدينة<select id="city">{"".join(f"<option>{c}</option>" for c in cities)}</select></label>{"".join(f'<ol class="week three city" data-city="{c}">{short(c)}</ol>' for c in cities)}</section>
<section class="two"><h2><a href="prices/">أكثر أسعار تبدلت</a></h2><table><tbody>{"".join(row(g) for g in movers)}</tbody></table><p><a href="prices/">كل الأسعار، {len(goods)} سلعة</a></p><p class="day" data-day="{p_day}">{when(p_day)}</p></section>
<section><h2><a href="health/">وين تتعالج</a></h2><p>مستشفيات ومراكز صحية في {len(places)} بلدية، و{len(blood)} مصرف دم.</p><ul class="flow">{"".join(f'<li><a href="health/?q={quote(m)}">{m}</a></li>' for m in ("طرابلس المركز", "بنغازي", "مصراتة", "سبها", "الزاوية", "البيضاء"))}</ul></section>
<section><h2><a href="services/">خدمات المواطن</a></h2><ul class="flow">{"".join(f'<li><a href="services/{u}/">{n}</a></li>' for n, u in quick.items())}</ul><p><a href="services/">كل الخدمات، {len(procs) + len(dawlati) + 2}</a></p></section></div>
<p class="source">للمبرمجين: <a href="data/">نفس البيانات ملفات JSON وقاعدة SQLite</a>، من غير مفتاح.</p>'''
page('', 'الأسعار والصرف والخدمات، في مكان واحد', 'أسعار السلع وسعر الصرف والطقس والمستشفيات والخدمات الحكومية في ليبيا، من مصادر رسمية منشورة، وتتحدث كل يوم.', 'من مصادر منشورة للناس، وتتحدث كل يوم.', body)
(OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{URL}{s.lstrip("/")}</loc><lastmod>{p_day}</lastmod></url>' for s in sorted(f.parent.relative_to(OUT).as_posix().replace('.', '') + '/' for f in OUT.rglob('index.html'))) + '</urlset>\n', encoding='utf-8')
print('pages', len(list(OUT.rglob('index.html'))), 'search', len(find), 'MB', round(sum(f.stat().st_size for f in OUT.rglob('*') if f.is_file()) / 1e6, 1))
