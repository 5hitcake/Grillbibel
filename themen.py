"""Übersichtsseiten themen/<url>/index.html (z. B. "Beilagen zum Grillen"), aufgerufen von build.py.

Texte stehen hier in THEMEN, Rezepte und Tabellen kommen automatisch aus quelle.html. Neue Rezepte erscheinen von selbst.
Alle Angaben in den Texten stammen aus den Rezepten: bei Änderungen dort bitte hier mitziehen. Links: [Text](rezept-url).
"""
import html
import json
import pathlib
import re
import shutil

ROOT = pathlib.Path(__file__).parent
LAMM = {'lammlachs', 'lammkarree', 'lammkeule'}
GRILL_KURZ = {'gas': 'Gasgrill', 'kohle': 'Kohlegrill', 'dutch': 'Dutch Oven', 'ohne': 'Ohne Grill'}


def art(*arten):
    return lambda r: r['kategorie'] in arten


def grill(m):
    return lambda r: m in r['methoden']


THEMEN = [
    {'url': 'rindfleisch-grillen', 'kurz': 'Rindfleisch', 'h1': 'Rindfleisch grillen', 'wahl': art('rind'), 'tabelle': True,
     'dek': 'Vom schnellen Steak bis zum Brisket, das einen ganzen Tag braucht: Rindfleisch-Rezepte mit Zeiten und Kerntemperaturen.',
     'text': ['Rind verzeiht wenig und belohnt viel. Beim [Steak](steak) entscheiden ein paar Grad: Wir nehmen es bei etwa 52 bis 55 °C vom Rost und lassen es offen ruhen. [Beef Brisket](beef-brisket) ist das Gegenteil, hier zerfällt das zähe Bindegewebe erst bei rund 95 °C.',
              'Für den Einstieg eignen sich [Burger Patties](burger-patties). Sie sind in 40 Minuten fertig, sollten aber immer ganz durchgegart sein.'],
     'tipps': ['Steaks mindestens 3 cm dick und gerade schneiden lassen. Keilförmige Stücke garen ungleichmäßig.', 'Nach dem Grillen offen ruhen lassen, nicht in Alufolie. Darin staut sich die Hitze.', 'Immer gegen die Faser aufschneiden, das macht jedes Stück zarter.'],
     'fragen': [('Welche Kerntemperatur braucht ein Steak?', 'Für Medium Rare peilen wir 52 bis 55 °C an. Nimm das Steak 1 bis 2 °C früher vom Grill, es zieht beim Ruhen nach.'), ('Warum müssen Burger durchgegart sein?', 'Beim Wolfen verteilen sich Bakterien von der Oberfläche im ganzen Fleisch. Deshalb brauchen Patties mindestens 70 °C im Kern.')]},
    {'url': 'schweinefleisch-grillen', 'kurz': 'Schweinefleisch', 'h1': 'Schweinefleisch grillen', 'wahl': art('schwein'), 'tabelle': True,
     'dek': 'Pulled Pork, Spare Ribs, Nackensteaks, Schaschlik und Schichtfleisch mit genauen Zeiten und Kerntemperaturen.',
     'text': ['Der Nacken ist das dankbarste Stück für den Grill, denn sein Fett hält ihn saftig. Daraus werden schnelle [Nackensteaks](nackensteaks), kompakt gespießtes [Schaschlik](schaschlik) oder [Pulled Pork](pulled-pork), das sich nach Stunden mit der Gabel zerzupfen lässt.',
              'Wer viel Zeit, aber wenig Arbeit investieren will, nimmt [Schichtfleisch](schichtfleisch). Nach etwa 40 Minuten Vorbereitung erledigt der Dutch Oven den Rest.'],
     'tipps': ['Bei Spare Ribs die Silberhaut abziehen, sonst zieht die Würze nicht ein.', 'Marinierte Nackensteaks nicht zu heiß angrillen. Zucker und Kräuter verbrennen schnell.', 'Pulled Pork nach Temperatur garen, nicht nach Uhr. Fertig ist es bei 95 °C.'],
     'fragen': [('Welche Kerntemperatur brauchen Nackensteaks?', 'Unser Rezept zielt auf 63 bis 65 °C. Bei 63 °C ist das Fleisch noch leicht rosa, bei 65 °C durchgegart und weiterhin saftig.'), ('Wie lange braucht Pulled Pork?', 'Im Dutch Oven etwa 3,5 Stunden, auf dem Gasgrill 5 bis 8 Stunden und klassisch auf dem Kugelgrill 16 bis 18 Stunden.')]},
    {'url': 'haehnchen-und-pute-grillen', 'kurz': 'Hähnchen & Pute', 'h1': 'Hähnchen und Pute grillen', 'wahl': art('gefluegel'), 'tabelle': True,
     'dek': 'Knusprige Haut, saftiges Fleisch: Wings, ganzes Hähnchen, Keulen und Putenbrust mit sicheren Kerntemperaturen.',
     'text': ['Geflügel muss durch sein, trocken werden muss es deshalb nicht. Der Trick ist fast immer derselbe: kurz direkt für die Farbe, dann indirekt fertig garen. So gelingen [Chicken Wings](chicken-wings) genauso wie das [ganze Hähnchen](ganzes-haehnchen).',
              'Bei [Putenbrust](putenbrust) zählt der Schnitt quer zur Faser. [Pulled Chicken](pulled-chicken) ist die schnelle und günstige Alternative zu Pulled Pork.'],
     'tipps': ['Aufgeklappte Keulen garen gleichmäßiger, weil sie überall gleich dick sind.', 'Wings früh und häufig wenden. Sie vertragen weniger Hitze am Stück als ein Steak.', 'Immer mit Thermometer arbeiten, denn die Garzeit hängt stark von Grill und Wetter ab.'],
     'fragen': [('Wann ist Hähnchen vom Grill durch?', 'In unseren Rezepten ab 75 °C Kerntemperatur, gemessen an der dicksten Stelle und nicht am Knochen.'), ('Wie wird die Haut am knusprigsten?', 'Als Butterfly-Hähnchen: Flach ausgebreitet bekommt die Haut die ganze Zeit direkte Oberhitze vom Deckel.')]},
    {'url': 'fisch-und-garnelen-grillen', 'kurz': 'Fisch & Garnelen', 'h1': 'Fisch und Garnelen grillen', 'wahl': art('fisch'), 'tabelle': True,
     'dek': 'Lachs, Flammlachs und Garnelen vom Grill, ohne dass etwas festklebt oder trocken wird.',
     'text': ['Fisch ist schneller fertig als fast alles andere auf dem Grill. [Lachs](lachs-vom-grill) braucht mit der 5-3-Methode nur acht Minuten auf der Plancha, [Garnelen-Spieße](garnelen-spiesse) etwa drei Minuten pro Seite.',
              'Für einen langen Abend am Feuer gibt es [Flammlachs](flammlachs-vom-holzfeuer). Er wird nicht gegrillt, sondern zieht neben dem Buchenholzfeuer langsam durch.'],
     'tipps': ['Lachs immer zuerst auf die Hautseite legen. Die Haut gibt Halt und schützt das Fleisch.', 'Rost oder Plancha vorher einölen, damit nichts kleben bleibt.', 'Garnelen mit Schale grillen. Sie schützt vor dem Austrocknen und gibt Geschmack.'],
     'fragen': [('Wie lange braucht Lachs auf dem Grill?', 'Mit der 5-3-Methode fünf Minuten auf der Haut und drei Minuten auf der Fleischseite, bei geschlossenem Deckel.'), ('Woran erkenne ich, dass Garnelen fertig sind?', 'Sobald an der dicksten Stelle nur noch ein kleiner glasiger Punkt zu sehen ist, müssen sie vom Grill.')]},
    {'url': 'lamm-grillen', 'kurz': 'Lamm', 'h1': 'Lamm grillen', 'wahl': lambda r: r['url'] in LAMM, 'tabelle': True,
     'dek': 'Lammlachs, Lammkarree und Lammkeule vom Gasgrill oder Kugelgrill, innen zartrosa.',
     'text': ['Lamm gibt es vom Grill in jedem Tempo. [Lammlachs](lammlachs) ist in einer Viertelstunde fertig, [Lammkarree](lammkarree) in einer halben. Für die [Lammkeule](lammkeule) solltest du je nach Methode zweieinhalb bis fünf Stunden einplanen.',
              'Kräuter, Knoblauch und Zitrus passen zu allen drei Stücken. Frische Kräuter kommen am besten erst nach dem Grillen dazu, damit sie nicht verbrennen.'],
     'tipps': ['Fettdeckel einritzen statt abschneiden, dann schmilzt das Fett ins Fleisch und die Würze zieht ein.', 'Sehnen und Silberhaut beim Lammkarree sorgfältig entfernen.', 'Den Rost zwischen den Seiten sauber halten, sonst verbrennen Marinadenreste.'],
     'fragen': [('Welche Kerntemperatur braucht Lamm?', 'Lammlachs vom Gasgrill nehmen wir bei 54 bis 57 °C vom Rost, Lammkarree je nach Grill bei 55 bis 60 °C. Die Keule liegt bei 58 bis 60 °C, Low & Slow bei 66 °C.')]},
    {'url': 'fingerfood-vom-grill', 'kurz': 'Fingerfood', 'h1': 'Fingerfood vom Grill', 'wahl': lambda r: r['kategorie'] == 'sonstiges' and r['url'] not in LAMM, 'tabelle': False,
     'dek': 'Bacon, Käse und alles, was man mit der Hand essen kann: Fingerfood für die Grillparty.',
     'text': ['Hier geht es um das, was weg ist, bevor das Hauptgericht fertig wird. [Shotgun Shells](shotgun-shells) sind rohe Cannelloni mit Hack und Cheddar im Baconmantel, [Moink Balls](moink-balls) haben einen Käsekern.',
              'Wenn es schnell gehen soll: [Bacon-Grillfackeln](bacon-grillfackeln-mit-ahornsirup-glasur) stehen nach 15 Minuten auf dem Tisch.'],
     'tipps': ['Zum Wickeln um Spieße eignet sich dünner Bacon. Für Shotgun Shells darf er dick sein.', 'Gefüllte Rollen an den Seiten gut zudrücken, damit wenig Käse ausläuft.', 'Vieles lässt sich vorbereiten und bis zum Grillen kalt stellen.'],
     'fragen': [('Muss man die Cannelloni für Shotgun Shells vorkochen?', 'Nein, sie kommen roh auf den Grill. Fettiges Hackfleisch und Bacon liefern die Feuchtigkeit, in der die Nudel gart.')]},
    {'url': 'beilagen-zum-grillen', 'kurz': 'Beilagen', 'h1': 'Beilagen zum Grillen', 'wahl': art('beilagen'), 'tabelle': False,
     'dek': 'Salate, Kartoffeln, Gemüse, Brot und Käse: Grillbeilagen, die mehr sind als Lückenfüller.',
     'text': ['Eine gute Beilage steht entweder schon fertig auf dem Tisch oder gart nebenbei mit. Für die erste Gruppe gibt es Salate wie den [Texas-BBQ-Kartoffelsalat](texas-bbq-kartoffelsalat-mit-bacon) oder den [Balkan-Nudelsalat](balkan-nudelsalat), die gut durchgezogen sogar besser schmecken.',
              'Für die zweite reicht oft eine Gusspfanne: [Ofenfeta](ofenfeta) braucht 20 Minuten, [Rosmarinkartoffeln](rosmarinkartoffeln) eine halbe Stunde. Und mit [Tornado-Kartoffeln](tornado-kartoffeln) gewinnst du jede Kinderrunde.'],
     'tipps': ['Kartoffeln für Salat nicht ganz weich kochen, dann bleiben die Würfel in Form.', 'Knoblauch und Kräuter erst zum Schluss in die heiße Pfanne geben, sonst werden sie bitter.', 'Im Lochwok kein Öl verwenden. Es tropft durch und verbrennt.'],
     'fragen': [('Welche Grillbeilagen kann man am Vortag machen?', 'Kartoffel- und Nudelsalate eignen sich am besten. Der Texas-BBQ-Kartoffelsalat zieht am liebsten über Nacht im Kühlschrank durch.'), ('Was passt für Gäste, die kein Fleisch essen?', 'Zum Beispiel Zucchini-Feta-Spieße, Ofenfeta, gegrilltes Brot mit Burrata oder Grillgemüse aus dem Lochwok.')]},
    {'url': 'grillsossen-und-dips', 'kurz': 'Soßen & Dips', 'h1': 'Grillsoßen und Dips selber machen', 'wahl': art('sossen'), 'tabelle': False,
     'dek': 'BBQ-Sauce, Dips und vegane Soßen zum Grillen, viele davon in zehn Minuten fertig.',
     'text': ['Selbst gemachte Soßen kosten wenig Zeit, und du bestimmst, wie süß, scharf oder rauchig sie werden. Die [Mango-Chili-Mayo](mango-chili-mayo) ist in fünf Minuten püriert, [Honig-Senf-Soße](honig-senf-sosse) und [Kräuter-Joghurt-Dip](kraeuter-joghurt-dip) in zehn verrührt.',
              'Für echte BBQ-Sauce lohnt sich der Topf: Die [Kentucky-Bourbon-Bacon-BBQ-Sauce](kentucky-bourbon-bacon-bbq-sauce) kocht gut zwei Stunden ein, die [Tomaten-BBQ-Soße](gekochte-tomaten-bbq-sosse) nur eine halbe.'],
     'tipps': ['Zum Einkochen dünnflüssige Passata nehmen. Dicke Tomatensauce wird zu fest.', 'Beim Einkochen öfter umrühren, damit am Topfboden nichts ansetzt.', 'Süße Soßen erst gegen Ende auf das Fleisch streichen, Zucker verbrennt schnell.'],
     'fragen': [('Welche Grillsoßen sind vegan?', 'Die Orangen-Senf-Soße, die rauchige Cocktail-Soße und die Curry-Ananas-Soße.')]},
    {'url': 'dutch-oven-rezepte', 'kurz': 'Dutch Oven', 'h1': 'Dutch-Oven-Rezepte', 'wahl': grill('dutch'), 'tabelle': False,
     'dek': 'Schichtfleisch, Pulled Pork, Ribs und Brot aus dem gusseisernen Topf, mit Kohle oder auf dem Gasgrill.',
     'text': ['Der Dutch Oven nimmt dir die Arbeit ab. Deckel drauf, gleichmäßige Hitze, und das Fleisch schmort im eigenen Saft. Der Klassiker ist [Schichtfleisch](schichtfleisch), aber auch [Spare Ribs](spare-ribs) fallen nach drei Stunden fast vom Knochen.',
              'Du brauchst dafür keine Feuerstelle: Die meisten dieser Rezepte funktionieren mit Briketts genauso wie auf dem Gasgrill. Und im umgedrehten Deckel backst du sogar [Maisbrot](maisbrot).'],
     'tipps': ['Den Boden mit Zwiebeln auslegen. Sie verhindern, dass das Fleisch auf dem heißen Guss verbrennt.', 'Zwischendurch prüfen, ob noch genug Flüssigkeit im Topf ist.', 'Offenes Räuchern geht im Topf nicht. Raucharoma kommt über den Rub oder etwas Rauchsalz.'],
     'fragen': [('Wie viele Briketts braucht ein Dutch Oven?', 'Bei unseren Spare Ribs sind es 5 unter dem Topf und 10 auf dem Deckel, beim Putentopf etwa 6 unten und 18 oben. Größe des Topfs und Qualität der Briketts spielen mit hinein.'), ('Funktioniert der Dutch Oven auch auf dem Gasgrill?', 'Ja. Stell ihn auf den Rost und regle über die Brenner. Die passende Einstellung steht in den Rezepten.')]},
    {'url': 'gasgrill-rezepte', 'kurz': 'Gasgrill', 'h1': 'Gasgrill-Rezepte', 'wahl': grill('gas'), 'tabelle': False,
     'dek': 'Rezepte für den Gasgrill mit Brennereinstellung, Zeiten und Temperaturen.',
     'text': ['Der größte Vorteil am Gasgrill ist die Kontrolle. Außenbrenner an, Mitte aus, und schon hast du eine indirekte Zone, in der auch große Stücke wie [Pulled Pork](pulled-pork) in Ruhe garen.',
              'Für kräftige Röstaromen beim [Steak](steak) heizt du mindestens 15 Minuten mit allen Brennern vor. Wer es knusprig mag, probiert das [Hähnchen](ganzes-haehnchen) vom Drehspieß.'],
     'tipps': ['Vor dem Auflegen den Rost abbürsten und einölen.', 'Rauch gibt es auch mit Gas: Räucherchips in eine Box oder ein Päckchen aus Alufolie geben.', 'Die Anzeige im Deckel weicht oft von der Temperatur am Rost ab. Miss dort, wo das Fleisch liegt.'],
     'fragen': [('Was heißt indirekt grillen?', 'Das Fleisch liegt nicht über einem brennenden Brenner. Der geschlossene Deckel verteilt die Hitze wie in einem Umluftofen.')]},
    {'url': 'holzkohlegrill-rezepte', 'kurz': 'Holzkohle', 'h1': 'Rezepte für Holzkohle und Kugelgrill', 'wahl': grill('kohle'), 'tabelle': False,
     'dek': 'Glut, Rauch und Geduld: Rezepte für Kugelgrill und Holzkohlegrill, vom Steak bis zum Low-and-Slow-Klassiker.',
     'text': ['Auf Holzkohle zählt, wo die Glut liegt. Einseitig angehäuft bekommst du eine heiße Zone zum Angrillen und eine kühlere zum Fertiggaren. So machen wir [Steak](steak) und [Lachs](lachs-vom-grill).',
              'Für lange Garzeiten legst du die Briketts als Ring oder Schnecke, die langsam durchbrennt. Damit laufen [Spare Ribs](spare-ribs) sechs Stunden und [Pulled Pork](pulled-pork) sogar über Nacht. [Schaschlik](schaschlik) gehört dagegen direkt über die Glut.'],
     'tipps': ['Kohle erst durchglühen lassen, dann auflegen.', 'Die Temperatur regelst du über die Lüftung: weniger Luft bedeutet weniger Hitze.', 'Den Deckel erst einen Spalt öffnen und kurz warten, sonst kann eine Stichflamme hochschlagen.'],
     'fragen': [('Was hilft bei Fettbrand?', 'Nimm das Fleisch kurz zur Seite und schließ den Deckel. Lösche brennendes Fett nie mit Wasser.')]},
]


def fuer_rezept(url):
    """Übersichten, in denen ein Rezept steht (erst Kategorie, dann Grillart)."""
    return [t for t in THEMEN if url in t.get('rezepte', ())]


def _links(text, bekannt, tiefe='../../'):
    def ersetze(m):
        if m.group(2) not in bekannt:
            raise SystemExit(f'themen.py: unbekanntes Rezept "{m.group(2)}"')
        return f'<a href="{tiefe}rezepte/{m.group(2)}/">{m.group(1)}</a>'
    return re.sub(r'\[([^\]]+)\]\(([^)]+)\)', ersetze, html.escape(text, quote=False))


METHODE = {'gas': 'Gas', 'kohle': 'Holzkohle', 'dutch': 'Dutch Oven', 'spiess': 'Drehspieß', 'biercan': 'Bier Can, Gas', 'biercan-kohle': 'Bier Can, Kohle',
           'butterfly': 'Butterfly', 'method53': '5-3-Methode', 'method4211': '4-2-1-1-Methode'}


def _tabelle(rezepte):
    zeilen = []
    for r in rezepte:
        for v in r['varianten']:
            w = v['werte']
            ziel = w.get('Kerntemperatur') or w.get('Garprobe')
            if ziel:
                name = html.escape(r['name']) + (f' <span>{METHODE.get(v["methode"], "")}</span>' if len(r['varianten']) > 1 else '')
                zeilen.append(f'<tr><td><a href="../../rezepte/{r["url"]}/{"#" + v["methode"] if len(r["varianten"]) > 1 else ""}">{name}</a></td>'
                              f'<td>{html.escape(w.get("Gesamtdauer", r["dauer"]))}</td><td>{html.escape(ziel)}</td></tr>')
    return ('<h2 class="h">Zeiten und Kerntemperaturen</h2><div class="thema-tabelle"><table><thead><tr><th>Rezept</th><th>Dauer</th><th>Fertig bei</th></tr></thead><tbody>'
            + ''.join(zeilen) + '</tbody></table></div>') if zeilen else ''


def vorbereiten(export):
    for t in THEMEN:
        t['rezepte'] = [r['url'] for r in export if t['wahl'](r)]


def seiten(export, basis, css, icons, thema_js, holz):
    bekannt = {r['url']: r for r in export}
    ordner = ROOT / 'themen'
    if ordner.exists():
        shutil.rmtree(ordner)
    urls = []
    for t in THEMEN:
        rezepte = [bekannt[u] for u in t['rezepte']]
        if not rezepte:
            continue
        url = basis + 'themen/' + t['url'] + '/'
        e = html.escape
        karten = ''.join(
            f'<a class="recipe-card is-live" href="../../rezepte/{r["url"]}/"><div class="recipe-thumb"><img loading="lazy" src="../../thumbs/{pathlib.Path(r["bild"]).stem}.webp" alt="{e(r["name"])}"></div>'
            f'<div class="recipe-body"><p class="recipe-title">{e(r["name"])}</p><div class="recipe-meta"><span>{" / ".join(GRILL_KURZ[m] for m in GRILL_KURZ if m in r["methoden"])}</span><span>·</span><span>{e(r["dauer"])}</span></div></div></a>' for r in rezepte)
        fragen = ''.join(f'<h3>{e(f)}</h3><p>{e(a)}</p>' for f, a in t['fragen'])
        weitere = ''.join(f'<a class="thema-chip" href="../{x["url"]}/">{e(x["kurz"])}</a>' for x in THEMEN if x is not t and x['rezepte'])
        daten = [{'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': t['h1'], 'description': t['dek'], 'url': url, 'inLanguage': 'de',
                  'mainEntity': {'@type': 'ItemList', 'numberOfItems': len(rezepte), 'itemListElement': [
                      {'@type': 'ListItem', 'position': i, 'url': basis + 'rezepte/' + r['url'] + '/'} for i, r in enumerate(rezepte, 1)]}},
                 {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
                     {'@type': 'ListItem', 'position': 1, 'name': 'Die Grillbibel', 'item': basis}, {'@type': 'ListItem', 'position': 2, 'name': t['h1'], 'item': url}]}]
        ld = json.dumps(daten, ensure_ascii=False).replace('</', '<\\/')
        titel = t['h1'] + (' mit Zeiten und Temperaturen' if 'ezepte' in t['h1'] else f': {len(rezepte)} Rezepte') + ' | Die Grillbibel'
        bild = basis + 'vorschau/' + pathlib.Path(rezepte[0]['bild']).stem + '-16x9.webp'
        seite = f'''<!DOCTYPE html>
<html lang="de">
<head>
<!-- Automatisch erzeugt. Texte stehen in themen.py. -->
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titel)}</title>
<meta name="description" content="{e(t['dek'], quote=True)}">
{icons}<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Die Grillbibel">
<meta property="og:locale" content="de_DE">
<meta property="og:title" content="{e(t['h1'])}">
<meta property="og:description" content="{e(t['dek'], quote=True)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{bild}">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="../../{css}">
<script type="application/ld+json">{ld}</script>
{thema_js}
</head>
<body>
{holz}
<div class="page thema-seite"><div class="side"><div class="wrap">
  <div class="topbar">
    <a class="brand" href="../../"><span class="flame">🔥</span> Grillbibel</a>
    <div class="topbar-links"><a class="home-link" href="../../">← Alle Rezepte</a><a class="home-link" href="../../#page-produkte">Empfehlungen</a></div>
  </div>
  <p class="recipe-eyebrow">Grillbibel · {len(rezepte)} Rezepte</p>
  <h1 class="recipe-title-h1">{e(t['h1'])}</h1>
  <p class="recipe-dek">{e(t['dek'])}</p>
  <div class="recipe-grid">{karten}</div>
  <div class="thema-text">
    <h2 class="h">Worauf es ankommt</h2>
    {''.join('<p>' + _links(p, bekannt) + '</p>' for p in t['text'])}
    <ul class="plain">{''.join('<li>' + e(x) + '</li>' for x in t['tipps'])}</ul>
    {_tabelle(rezepte) if t['tabelle'] else ''}
    <h2 class="h">Häufige Fragen</h2>
    {fragen}
    <h2 class="h">Weitere Themen</h2>
    <div class="thema-chips">{weitere}</div>
  </div>
  <footer><span>Die Grillbibel</span><div class="footer-links"><a href="../../#rezept-einreichen">Rezept einreichen</a><a href="../../#page-impressum">Impressum</a><a href="../../#page-datenschutz">Datenschutz</a></div></footer>
</div></div></div>
<script src="../../js/thema.js"></script>
<script src="../../js/zaehler.js"></script>
<script src="../../js/app.js"></script>
</body>
</html>
'''
        ziel = ordner / t['url']
        ziel.mkdir(parents=True)
        (ziel / 'index.html').write_text(seite, encoding='utf-8')
        urls.append(url)
    return urls
