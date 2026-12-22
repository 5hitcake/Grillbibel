"""Pinterest: Hochkantbild je Rezept (pins/<url>.jpg, 1000x1500) und ein Feed je Pinnwand
(pinterest-fleisch.xml, -fisch, -beilagen, -sossen), der jeden Tag um ein Rezept wächst.

Wird von build.py aufgerufen. Vorhandene Bilder bleiben; zum Neuerzeugen die Datei in pins/ löschen.
"""
import datetime
import email.utils
import html
import pathlib
import re

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = pathlib.Path(__file__).parent
PRO_TAG, ZUM_START = 1, 2  # neue Rezepte je Pinnwand und Tag; Mindestzahl am Anfang
PINNWAENDE = {'fleisch': ('Fleisch vom Grill', None),  # None = alles Übrige
              'fisch': ('Fisch vom Grill', {'fisch'}), 'beilagen': ('Grillbeilagen', {'beilagen'}),
              'sossen': ('Grillsoßen', {'sossen'})}
BRAUN, ROT, CREME = (43, 29, 16), (143, 44, 5), (255, 248, 236)


def schrift(name, groesse):
    return ImageFont.truetype(str(ROOT / 'fonts' / name), groesse)


def titel(d, text, breite=880):
    """Größte Schrift, bei der der Name in höchstens zwei ausgewogene Zeilen passt."""
    worte = text.replace('-', '- ').split(' ')
    def zusammen(w):
        return ' '.join(w).replace('- ', '-')
    for groesse in range(176, 60, -4):
        f = schrift('BebasNeue.ttf', groesse)
        moeglich = [[zusammen(worte)]] if groesse >= 120 or len(worte) == 1 else []
        moeglich += sorted(([zusammen(worte[:i]), zusammen(worte[i:])] for i in range(1, len(worte))),
                           key=lambda z: max(d.textlength(x, font=f) for x in z)) if groesse <= 136 else []
        for zeilen in moeglich:
            if max(d.textlength(z, font=f) for z in zeilen) <= breite:
                return f, groesse, zeilen
    return f, groesse, [zusammen(worte)]


def pin_bild(r, ziel):
    im = Image.new('RGB', (1000, 1500), CREME)
    foto = ImageOps.exif_transpose(Image.open(ROOT / r['image'])).convert('RGB')
    d = ImageDraw.Draw(im)
    f, groesse, zeilen = titel(d, r['name'].upper())
    hoehe = 150 + int(groesse * .92) * len(zeilen) + 130  # Feld unter dem Foto
    oben = 1500 - hoehe
    im.paste(ImageOps.fit(foto, (1000, oben), Image.LANCZOS), (0, 0))
    holz = ImageOps.fit(Image.open(ROOT / 'holz-hell.jpg').convert('RGB'), (1000, hoehe), Image.LANCZOS)
    im.paste(Image.blend(holz, Image.new('RGB', holz.size, CREME), .5), (0, oben))
    d.rectangle((0, oben, 1000, oben + 10), fill=(193, 68, 14))
    mono = 'PlexMono-SemiBold.ttf'
    d.text((60, oben + 62), f"{r['animalLabel']} · {r['durationLabel']}", font=schrift(mono, 36), fill=ROT, anchor='lm')
    y = oben + 104
    for z in zeilen:
        d.text((60, y), z, font=f, fill=BRAUN, anchor='lt')
        y += int(groesse * .92)
    d.rounded_rectangle((60, 1392, 940, 1460), 34, fill=(193, 68, 14))
    d.text((500, 1426), 'Ganzes Rezept: diegrillbibel.de', font=schrift(mono, 36), fill=(255, 255, 255), anchor='mm')
    ziel.parent.mkdir(exist_ok=True)
    im.save(ziel, quality=88, optimize=True)


def reihenfolge(rezepte):
    """Kategorien abwechseln, damit nicht zehn Soßen nacheinander kommen."""
    stapel = {}
    for r in rezepte:
        stapel.setdefault(r['animal'], []).append(r)
    aus = []
    while any(stapel.values()):
        aus += [s.pop(0) for s in stapel.values() if s]
    return aus


def pinnwand(r):
    return next((k for k, (_, arten) in PINNWAENDE.items() if arten and r['animal'] in arten), 'fleisch')


def pins(rezepte, texte, stand, basis):
    """stand: {url: Datum, seit wann im Feed}. Gibt den neuen Stand zurück und schreibt die Feeds."""
    for r in rezepte:
        ziel = ROOT / 'pins' / (r['url'] + '.jpg')
        if r['image'] and not ziel.exists():
            pin_bild(r, ziel)
    heute = datetime.date.today().isoformat()
    e = html.escape
    # Sätze, die nur auf der Website Sinn ergeben ("Grillmethode wählen"), nicht in den Pin übernehmen
    texte = {u: ' '.join(x for x in re.split(r'(?<=[.!?])\s+', t) if 'Grillmethode' not in x) for u, t in texte.items()}
    for wand, (name, _) in PINNWAENDE.items():
        meine = [r for r in rezepte if r['image'] and pinnwand(r) == wand]
        schon = [stand[r['url']] for r in meine if stand.get(r['url'], 'manuell') != 'manuell']
        anzahl = max(PRO_TAG - schon.count(heute), ZUM_START - len(schon), 0)
        for r in [r for r in reihenfolge(meine) if r['url'] not in stand][:anzahl]:
            stand[r['url']] = heute
        eintraege = []
        for r in sorted((r for r in meine if stand.get(r['url'], 'manuell') != 'manuell'),
                        key=lambda r: stand[r['url']], reverse=True)[:60]:
            link, bild = basis + 'rezepte/' + r['url'] + '/', ROOT / 'pins' / (r['url'] + '.jpg')
            zeit = datetime.datetime.fromisoformat(stand[r['url']] + 'T12:00:00+00:00')
            text = (texte[r['url']] + ' Ganzes Rezept mit Mengen, Zeiten und Temperaturen auf diegrillbibel.de.').strip()
            eintraege.append(
                f'<item><title>{e(r["name"])}</title><link>{link}</link><guid isPermaLink="true">{link}</guid>'
                f'<pubDate>{email.utils.format_datetime(zeit)}</pubDate><description>{e(text)}</description>'
                f'<enclosure url="{basis}pins/{r["url"]}.jpg" length="{bild.stat().st_size}" type="image/jpeg"/></item>')
        (ROOT / f'pinterest-{wand}.xml').write_text(
            f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Grillbibel: {name}</title>'
            f'<link>{basis}</link><description>{name}, Rezepte von diegrillbibel.de</description><language>de</language>\n'
            + '\n'.join(eintraege) + '\n</channel></rss>\n', encoding='utf-8')
    return stand
