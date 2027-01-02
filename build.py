#!/usr/bin/env python3
"""Erzeugt aus quelle.html die Startseite (index.html), die einzelnen Rezeptseiten, Vorschaubilder, sitemap.xml und rezepte.json.

rezepte.json ist die Datenquelle für die Instagram-Automatik (Repo IGautomation).

quelle.html ist die einzige Quelle: Alles wird nur dort bearbeitet. index.html ist dieselbe Seite ohne die
Rezepttexte, damit Google sie nicht doppelt sieht und die Startseite schnell lädt.
Läuft bei jedem Push automatisch (.github/workflows/seiten-bauen.yml), lokal mit: python3 build.py
Eine eigene Domain wird übernommen, sobald die Datei CNAME im Repo liegt.
"""
import datetime, hashlib, html, json, pathlib, re, shutil, sys, urllib.parse
from PIL import Image, ImageOps
from pins import pins
import themen

ROOT = pathlib.Path(__file__).parent
HEUTE = datetime.date.today().isoformat()
# Einmal vergebene Daten (Veröffentlichung, Reel, Pinterest) stehen in rezepte.json und bleiben erhalten
ALT = {r['url']: r for r in json.loads((ROOT / 'rezepte.json').read_text(encoding='utf-8'))['rezepte']} if (ROOT / 'rezepte.json').exists() else {}
BASE = 'https://5hitcake.github.io/Grillbibel/'
if (ROOT / 'CNAME').exists():
    BASE = 'https://' + (ROOT / 'CNAME').read_text().strip() + '/'

src = (ROOT / 'quelle.html').read_text(encoding='utf-8')
# Kennung am Stylesheet, damit Browser nach einer Änderung sofort die neue Fassung laden
CSS = 'css/style.css?v=' + hashlib.sha1((ROOT / 'css/style.css').read_bytes()).hexdigest()[:8]
neu = re.sub(r'css/style\.css(\?v=\w+)?', CSS, src, count=1)
if neu != src:
    (ROOT / 'quelle.html').write_text(neu, encoding='utf-8')
    src = neu


def text(fragment):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', fragment))).strip()


def attr(value):
    return html.escape(value, quote=True)


def field(obj, key):
    m = re.search(r'\b' + key + r':\s*"([^"]*)"', obj)
    return m.group(1) if m else ''


# Liegt zu einem Rezept ein Reel unter reels/<url>.mp4, wird es für das Rezept des Tages eingetragen
def add_reel(m):
    if ' reel:"' in m.group(0) or not (ROOT / 'reels' / (m.group(2) + '.mp4')).exists():
        return m.group(0)
    return m.group(1) + ' reel:"reels/' + m.group(2) + '.mp4",'


# Startseite: Adresse in den Metadaten aktuell halten
new = re.sub(r'(<link rel="canonical" href=")[^"]*', r'\g<1>' + BASE, src)
new = re.sub(r'(<meta property="og:url" content=")[^"]*', r'\g<1>' + BASE, new)
new = re.sub(r'(<meta property="og:image" content=")[^"]*', r'\g<1>' + BASE + 'og-vorschau.jpg', new)
new = re.sub(r'(\{ name:"[^"]+", url:"([^"]+)",)(?: reel:"[^"]*",)?', add_reel, new)
if new != src:
    (ROOT / 'quelle.html').write_text(new, encoding='utf-8')
    src = new

block = src[src.index('var recipes = ['):]
block = block[:block.index('];')]
recipes = []
for obj in re.findall(r'\{[^{}]*\bpage:\s*"page-[^{}]*\}', block):
    r = {k: field(obj, k) for k in ('name', 'animal', 'animalLabel', 'durationLabel', 'status', 'page', 'image', 'url', 'credit', 'kueche')}
    r['url'] = r['url'] or r['page'].replace('page-', '', 1)
    if r['status'] == 'live':
        recipes.append(r)
if not recipes:
    sys.exit('Keine Rezepte in quelle.html gefunden')
urls = [r['url'] for r in recipes]
if len(set(urls)) != len(urls):
    sys.exit('Doppelte url: ' + ', '.join(sorted({u for u in urls if urls.count(u) > 1})))

# Kleine Vorschaubilder für Karten und Kategorien
thumbs = ROOT / 'thumbs'
thumbs.mkdir(exist_ok=True)
wanted = {r['image'] for r in recipes if r['image']} | {p.name for p in ROOT.glob('cat-*.jpg')}
for name in sorted(wanted):
    source = ROOT / name
    if not source.exists():
        print('Bild fehlt:', name)
        continue
    im = Image.open(source).convert('RGB')
    im.thumbnail((640, 640))
    target = thumbs / (source.stem + '.webp')
    im.save(target, 'WEBP', quality=74, method=6)

THEME = re.search(r'<script>\(function\(\)\{try\{var t=localStorage.*?</script>', src).group(0)
HEART = re.search(r"var heartIcon = '(.*?)';", src).group(1)
WOOD = re.search(r'<div class="bg-wood".*?</div>\s*</div>', src, re.S).group(0)


def page_html(page_id):
    start = src.index('<div class="page" id="%s"' % page_id)
    depth = 0
    for m in re.finditer(r'<div\b|</div>', src[start:]):
        depth += 1 if m.group(0) != '</div>' else -1
        if depth == 0:
            return src[start:start + m.end()]
    raise ValueError(page_id)


def local(fragment):
    """Pfade zu Bildern auf die Lage unter rezepte/<name>/ anpassen"""
    return re.sub(r'(\ssrc=")(?!https?:|data:|/)', r'\1../../', fragment)


def section_items(body, heading, css):
    m = re.search(r'<h2 class="h">' + heading + r'.*?<(?:ul|ol) class="' + css + r'[^"]*">(.*?)</(?:ul|ol)>', body, re.S)
    return re.findall(r'<li>(.*?)</li>', m.group(1), re.S) if m else []


FORMATE = {'1x1': (1100, 1100), '4x3': (1200, 900), '16x9': (1280, 720)}


def google_bilder(name):
    """Rezeptbild in den drei Formaten, die Google für die Suche empfiehlt (vorschau/). Vorhandene bleiben."""
    aus = []
    for f, groesse in FORMATE.items():
        ziel = ROOT / 'vorschau' / (pathlib.Path(name).stem + '-' + f + '.webp')
        if not ziel.exists():
            ziel.parent.mkdir(exist_ok=True)
            ImageOps.fit(Image.open(ROOT / name).convert('RGB'), groesse, Image.LANCZOS).save(ziel, 'WEBP', quality=78, method=5)
        aus.append(BASE + 'vorschau/' + ziel.name)
    return aus


GRILLART = {'gas': 'Gasgrill', 'kohle': 'Holzkohlegrill', 'dutch': 'Dutch Oven'}


def schritt_id(method, n):
    """Anker eines Zubereitungsschritts, z. B. schritt-gas-3 (Google verlinkt damit einzelne Schritte)"""
    return 'schritt-%s%d' % (method + '-' if method else '', n)


def schritt_anker(body):
    """Jedem Schritt in jeder Grillart-Variante seinen Anker geben"""
    def liste(m):
        teil = body[:m.start()]
        methode = re.findall(r'<div class="method-panel"[^>]*data-method="([^"]+)"', teil)
        zaehler = iter(range(1, 1000))
        methode = methode[-1] if methode else ''
        return re.sub(r'<li>', lambda _: '<li id="%s">' % schritt_id(methode, next(zaehler)), m.group(0))
    return re.sub(r'<ol class="steps">.*?</ol>', liste, body, flags=re.S)


GRILL_KURZ = themen.GRILL_KURZ


def grillarten(r):
    """Namen der Grillarten eines Rezepts, immer in derselben Reihenfolge"""
    m = methods_of(r['page'])
    return [name for k, name in GRILL_KURZ.items() if k in m]


def stichwoerter(r):
    """Stichwörter nur aus vorhandenen Angaben: Name, Kategorie, Grillarten, Übersichtsseiten"""
    woerter = [r['name']]
    if r['animalLabel'] not in ('Sonstiges', ''):
        woerter.append(r['animalLabel'])
    woerter += [GRILLART[m] for m in methods_of(r['page']) if m in GRILLART]
    woerter += [t['h1'] for t in themen.fuer_rezept(r['url'])]
    return ', '.join(dict.fromkeys(woerter))


def structured(r, body, dek):
    panel = body[body.index('class="method-panel"'):] if 'class="method-panel"' in body else body
    methode = re.match(r'class="method-panel"[^>]*data-method="([^"]+)"', panel)
    methode = methode.group(1) if methode else ''
    data = {'@context': 'https://schema.org', '@type': 'Recipe', 'name': r['name'], 'description': dek,
            'inLanguage': 'de', 'url': BASE + 'rezepte/' + r['url'] + '/',
            'author': {'@type': 'Person', 'name': r['credit']} if r['credit'] else {'@type': 'Organization', 'name': 'Grillbibel'},
            'recipeCategory': r['animalLabel'], 'keywords': stichwoerter(r), 'datePublished': r['datum']}
    if r['kueche']:
        data['recipeCuisine'] = r['kueche']
    if r['reel_datum']:
        data['video'] = {'@type': 'VideoObject', 'name': r['name'] + ' in Kurzform', 'description': dek,
                         'thumbnailUrl': [BASE + 'reels/' + r['url'] + '.jpg'], 'contentUrl': BASE + 'reels/' + r['url'] + '.mp4',
                         'uploadDate': r['reel_datum'] + 'T12:00:00+00:00'}
    if r['image']:
        data['image'] = google_bilder(r['image'])
    data['recipeIngredient'] = [text(i) for i in section_items(panel, 'Zutaten', 'plain')]
    steps = []
    for i in section_items(panel, 'Zubereitung', 'steps'):
        t = re.search(r'<p class="step-title">(.*?)</p>', i, re.S)
        b = re.search(r'<div class="step-body">(.*)</div>', i, re.S)
        steps.append({'@type': 'HowToStep', 'name': text(t.group(1)) if t else '', 'text': text(b.group(1)) if b else text(i),
                      'url': data['url'] + '#' + schritt_id(methode, len(steps) + 1)})
    data['recipeInstructions'] = steps
    meta = {text(a): text(b) for a, b in re.findall(r'<p class="meta-label">(.*?)</p>\s*<p class="meta-value">(.*?)</p>', panel, re.S)[:4]}
    m = re.fullmatch(r'~?\s*([\d,]+) (Min|Std)', meta.get('Gesamtdauer', ''))
    if m:
        minutes = round(float(m.group(1).replace(',', '.')) * (60 if m.group(2) == 'Std' else 1))
        data['totalTime'] = 'PT%dM' % minutes
    if meta.get('Personen'):
        data['recipeYield'] = meta['Personen'] + ' Personen'
    elif meta.get('Ergibt'):
        data['recipeYield'] = meta['Ergibt']
    elif 'Person' in meta.get('Menge', ''):
        data['recipeYield'] = '1 Person'
    return data


WERBUNG = re.compile(r'<div class="tip-box">((?:(?!</div>).)*?product-card-badge(?:(?!</div>).)*)</div>', re.S)


def anzeige(body):
    """Erster Partner-Hinweis im Rezept, für den gekennzeichneten Hinweis im Instagram-Beitrag."""
    m = WERBUNG.search(body)
    t = re.match(r'(.*?)<a [^>]*>(.*?)</a>', m.group(1), re.S) if m else None
    return {'einleitung': re.sub(r'^\W+|\W+$', '', text(t.group(1))), 'produkt': text(t.group(2))} if t else None


def methods_of(page):
    obj = next(o for o in re.findall(r'\{[^{}]*\}', block) if 'page:"%s"' % page in o)
    m = re.search(r'methods:\s*\[([^\]]*)\]', obj)
    return re.findall(r'"(\w+)"', m.group(1)) if m else []


def extras(part):
    """Rubs, Marinaden und Soßen aus den Infoboxen im Zutaten-Abschnitt (ohne Werbung)."""
    m = re.search(r'<h2 class="h">Zutaten.*?</section>', part, re.S)
    out = []
    for box in re.findall(r'<div class="tip-box">(.*?)</div>', m.group(0) if m else '', re.S):
        if 'Anzeige' in box or 'sponsored' in box:
            continue
        for stueck in re.split(r'<br>\s*<br>', box):
            t = re.match(r'\s*<strong>(.*?)</strong>(.*)', stueck, re.S)
            if t:
                out.append({'titel': text(t.group(1)).rstrip(' :'), 'text': text(t.group(2)).lstrip(' :')})
    return out


def panel_data(part, method):
    img = re.search(r'class="hero-img"[^>]*src="([^"]+)"|src="([^"]+)"[^>]*class="hero-img"', part)
    tip = re.search(r'<div class="tip-box"><strong>Gut zu wissen:</strong>(.*?)</div>', part, re.S)
    steps = []
    for i in section_items(part, 'Zubereitung', 'steps'):
        t = re.search(r'<p class="step-title">(.*?)</p>', i, re.S)
        b = re.search(r'<div class="step-body">(.*)</div>', i, re.S)
        steps.append({'titel': text(t.group(1)) if t else '', 'text': text(b.group(1)) if b else text(i)})
    head = re.search(r'<h2 class="h">(Zutaten.*?)</h2>', part, re.S)
    return {'methode': method,
            'bild': (img.group(1) or img.group(2)) if img else '',
            'werte': {text(a): text(b) for a, b in re.findall(r'<p class="meta-label">(.*?)</p>\s*<p class="meta-value">(.*?)</p>', part, re.S)[:4]},
            'zutaten_titel': text(head.group(1)) if head else 'Zutaten',
            'zutaten': [text(i) for i in section_items(part, 'Zutaten', 'plain')],
            'dazu': extras(part),
            'schritte': steps,
            'tipp': text(tip.group(1)) if tip else ''}


themen.vorbereiten([{'url': r['url'], 'kategorie': r['animal'], 'methoden': methods_of(r['page'])} for r in recipes])
ICONS = '''<link rel="icon" href="../../favicon.ico" sizes="48x48">
<link rel="icon" href="../../favicon.svg" type="image/svg+xml">
<link rel="icon" href="../../favicon-192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="../../apple-touch-icon.png">
<link rel="manifest" href="/manifest.webmanifest">
<meta name="theme-color" content="#e9dcc7" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#1c140d" media="(prefers-color-scheme: dark)">
<meta name="apple-mobile-web-app-title" content="Grillbibel">
<meta name="robots" content="max-image-preview:large">
'''
APP_KARTE = re.search(r'<div class="app-karte".*?</div>', src).group(0) + '\n'
out = ROOT / 'rezepte'
export = []
if out.exists():
    shutil.rmtree(out)
warnings = []
for r in recipes:
    alt = ALT.get(r['url'], {})
    r['datum'] = alt.get('datum') or HEUTE
    r['bild_stand'] = hashlib.sha1((ROOT / r['image']).read_bytes()).hexdigest()[:10] if r['image'] else ''
    if alt.get('bild_stand', r['bild_stand']) != r['bild_stand']:  # neues Foto: abgeleitete Bilder neu erzeugen
        for alt_bild in [ROOT / 'pins' / (r['url'] + '.jpg'), *(ROOT / 'vorschau').glob(pathlib.Path(r['image']).stem + '-*x*.webp')]:
            alt_bild.unlink(missing_ok=True)
    r['reel_datum'] = (alt.get('reel_datum') or HEUTE) if (ROOT / 'reels' / (r['url'] + '.mp4')).exists() else ''
    body = page_html(r['page'])
    dek_m = re.search(r'<p class="recipe-dek">(.*?)</p>', body, re.S)
    dek = text(dek_m.group(1)) if dek_m else r['name']
    ohne_werbung = WERBUNG.sub('', body)
    data = structured(r, ohne_werbung, dek)
    if not data['recipeIngredient'] or not data['recipeInstructions']:
        warnings.append(r['name'])

    if 'class="method-panel"' in body:
        parts = re.split(r'(?=<div class="method-panel")', ohne_werbung)[1:]
        variants = [panel_data(p, re.search(r'data-method="([^"]+)"', p).group(1)) for p in parts]
    else:
        variants = [panel_data(ohne_werbung, '')]
    export.append({'url': r['url'], 'name': r['name'], 'kategorie': r['animal'],
                   'kategorie_name': r['animalLabel'], 'dauer': r['durationLabel'], 'bild': r['image'],
                   'credit': r['credit'], 'beschreibung': dek,
                   'methoden': methods_of(r['page']),
                   'anzeige': anzeige(body),
                   'datum': r['datum'], 'bild_stand': r['bild_stand'], 'reel_datum': r['reel_datum'],
                   'varianten': variants})

    topbar = ('<div class="topbar">\n    <a class="brand" href="../../"><span class="flame">🔥</span> Grillbibel</a>\n'
              '    <div class="topbar-links"><a class="home-link" href="../../">← Alle Rezepte</a>'
              '<a class="home-link" href="../../#page-produkte">Empfehlungen</a>'
              '<button type="button" class="fav-toggle" aria-pressed="false">' + HEART + '<span class="fav-toggle-label">Merken</span></button></div>\n  </div>')
    body = re.sub(r'<div class="topbar">.*?</div>', lambda m: topbar, body, count=1, flags=re.S)
    body = re.sub(r'(<div class="page" id="[^"]+") hidden', r'\1', body, count=1)
    body = body.replace('<img loading="lazy" class="hero-img"', '<img class="hero-img"', 1)
    body = schritt_anker(local(body))
    if r['credit'] and dek_m:
        c = attr(r['credit'])
        if re.fullmatch(r'@[A-Za-z0-9._]+', r['credit']):
            c = '<a href="https://www.instagram.com/%s/" target="_blank" rel="noopener">%s</a>' % (r['credit'][1:], c)
        body = body.replace(dek_m.group(0), dek_m.group(0) + '\n  <p class="recipe-credit">Rezept von ' + c + '</p>', 1)

    if r['image'] and dek_m:
        ziel = 'https://www.pinterest.com/pin/create/button/?' + urllib.parse.urlencode({
            'url': BASE + 'rezepte/' + r['url'] + '/', 'media': BASE + 'pins/' + r['url'] + '.jpg',
            'description': r['name'] + ' vom Grill: ganzes Rezept auf diegrillbibel.de' if r['animal'] not in ('sossen', 'beilagen')
            else r['name'] + ': ganzes Rezept auf diegrillbibel.de'}, quote_via=urllib.parse.quote)
        body = body.replace(dek_m.group(0), dek_m.group(0) + '\n  <p class="pin-zeile"><a class="pin-knopf" href="' + attr(ziel)
                            + '" target="_blank" rel="noopener noreferrer">📌 Auf Pinterest merken</a></p>', 1)

    arten = grillarten(r)
    if arten and dek_m:
        body = body.replace(dek_m.group(0), dek_m.group(0) + '\n  <p class="grillarten">' + ('' if arten == ['Ohne Grill'] else '<span>Geeignet für</span>')
                            + ''.join('<b>' + a + '</b>' for a in arten) + '</p>', 1)

    i = recipes.index(r)
    order = recipes[i + 1:] + recipes[:i]
    more = ([x for x in order if x['animal'] == r['animal']] + [x for x in order if x['animal'] != r['animal']])[:4]
    cards = ''.join(
        '<a class="recipe-card is-live" href="../%s/"><div class="recipe-thumb"><img loading="lazy" src="../../thumbs/%s.webp" alt="%s"></div>'
        '<div class="recipe-body"><p class="recipe-title">%s</p><div class="recipe-meta"><span>%s</span><span>·</span><span>%s</span></div></div></a>'
        % (x['url'], pathlib.Path(x['image']).stem, attr(x['name']), html.escape(x['name']), ' / '.join(grillarten(x)), html.escape(x['durationLabel'])) for x in more)
    video = ('<section class="rezept-video"><h2 class="h">Kurzvideo</h2><video controls playsinline preload="none" '
             'poster="../../reels/%s.jpg" src="../../reels/%s.mp4" aria-label="Kurzvideo: %s"></video></section>\n'
             % (r['url'], r['url'], attr(r['name']))) if r['reel_datum'] else ''
    mehr = ''.join('<a class="thema-chip" href="../../themen/%s/">%s</a>' % (t['url'], html.escape(t['h1'])) for t in themen.fuer_rezept(r['url']))
    video += '<div class="thema-chips thema-chips-rezept">' + mehr + '</div>\n' if mehr else ''
    tail = (video + APP_KARTE + '<section class="more-recipes"><h2 class="h">Weitere Rezepte</h2><div class="recipe-grid">' + cards + '</div></section>\n'
            '<footer><span>Grillbibel</span><div class="footer-links"><a href="../../#rezept-einreichen">Rezept einreichen</a>'
            '<a href="../../#page-impressum">Impressum</a><a href="../../#page-datenschutz">Datenschutz</a></div></footer>\n')
    footer = re.search(r'<div class="recipe-footer">.*?</div>\n?', body, re.S)
    body = body[:footer.end()] + tail + body[footer.end():] if footer else body

    title = r['name'] + ' — Rezept mit Zeiten und Temperaturen | Grillbibel'
    url = BASE + 'rezepte/' + r['url'] + '/'
    image = ('<meta property="og:image" content="%s">\n' % (BASE + r['image'])) if r['image'] else ''
    ld = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    doc = f'''<!DOCTYPE html>
<html lang="de">
<head>
<!-- Automatisch erzeugt von build.py. Änderungen bitte in quelle.html machen. -->
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{attr(dek)}">
{ICONS}<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Die Grillbibel">
<meta property="og:locale" content="de_DE">
<meta property="og:title" content="{attr(r['name'])}">
<meta property="og:description" content="{attr(dek)}">
<meta property="og:url" content="{url}">
{image}<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="../../{CSS}">
<script type="application/ld+json">{ld}</script>
{THEME}
</head>
<body>
{local(WOOD)}
{body}
<script src="../../js/thema.js"></script>
<script src="../../js/vendor/supabase.js"></script>
<script src="../../js/bewertungen.js"></script>
<script src="../../js/nachgegrillt.js"></script>
<script src="../../js/rezept.js"></script>
<script src="../../js/zaehler.js"></script>
<script src="../../js/app.js"></script>
</body>
</html>
'''
    target = out / r['url']
    target.mkdir(parents=True)
    (target / 'index.html').write_text(doc, encoding='utf-8')

# Startseite ohne Rezepttexte; dafür echte Links auf alle Rezepte, die das Skript später durch die Karten ersetzt
start = src
for r in recipes:
    start = re.sub(r'(?:<!-- =+ -->\s*<!-- [^\n]* PAGE -->\s*<!-- =+ -->\s*)?' + re.escape(page_html(r['page'])) + r'\s*', '', start, count=1)
links = ''.join('<a class="recipe-card is-live" href="rezepte/%s/"><div class="recipe-body"><p class="recipe-title">%s</p></div></a>'
                % (r['url'], html.escape(r['name'])) for r in recipes)
start = start.replace('id="recipeGrid"></div>', 'id="recipeGrid">' + links + '</div>', 1)
start = start.replace('<!-- THEMEN -->', ''.join('<a class="thema-chip" href="themen/%s/">%s</a>' % (t['url'], html.escape(t['kurz'])) for t in themen.THEMEN if t['rezepte']), 1)
start = re.sub(r'(id="resultCount">)[^<]*', r'\g<1>%d Rezepte' % len(recipes), start, count=1)
dek_reel = {x['url']: x['beschreibung'] for x in export if x['reel_datum']}
tagesplan = ROOT / 'reels' / 'tagesplan.json'  # Rezept des Tages je Datum, gepflegt von tagesreel.py
tagesplan = {t: e['url'] for t, e in json.loads(tagesplan.read_text(encoding='utf-8')).items()} if tagesplan.exists() else {}
start = start.replace('</head>', '<script>window.grillbibelPlan = ' + json.dumps(tagesplan) + '; window.grillbibelDek = ' + json.dumps(dek_reel, ensure_ascii=False).replace('</', '<\\/') + ';</script>\n</head>', 1)
start = start.replace('<!DOCTYPE html>\n', '<!DOCTYPE html>\n<!-- Automatisch erzeugt von build.py. Änderungen bitte in quelle.html machen. -->\n', 1)
(ROOT / 'index.html').write_text(start, encoding='utf-8')

themen_urls = themen.seiten(export, BASE, CSS, ICONS, THEME, local(WOOD))
stand = pins(recipes, {x['url']: x['beschreibung'] for x in export},
             {u: a['pin'] for u, a in ALT.items() if a.get('pin')}, BASE)
for x in export:
    x['pin'] = stand.get(x['url'], '')
(ROOT / 'rezepte.json').write_text(json.dumps({'basis': BASE, 'rezepte': export}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
(ROOT / 'robots.txt').write_text('User-agent: *\nAllow: /\nDisallow: /quelle.html\n\nSitemap: ' + BASE + 'sitemap.xml\n', encoding='utf-8')
(ROOT / 'sitemap.xml').write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + ''.join('  <url><loc>%s</loc></url>\n' % u for u in [BASE] + themen_urls + [BASE + 'rezepte/' + r['url'] + '/' for r in recipes])
    + '</urlset>\n', encoding='utf-8')
print(len(recipes), 'Rezeptseiten erzeugt.', 'Ohne Zutaten oder Schritte: ' + ', '.join(warnings) if warnings else '')
