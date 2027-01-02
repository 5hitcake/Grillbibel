# Grillbibel

Ein digitales Grill-Kochbuch mit eigens aufbereiteten Rezepten für Gasgrill, Holzkohle und Dutch Oven.

Live: https://diegrillbibel.de/

## Aufbau

- `quelle.html`: Startseite und **einzige Quelle aller Rezepte**. Nur hier bearbeiten.
- `index.html`, `rezepte/`, `thumbs/`, `vorschau/`, `pins/`, `sitemap.xml`: automatisch erzeugt, nicht von Hand ändern.
- `build.py`: erzeugt diese Dateien. Läuft nach jedem Push von selbst (GitHub Actions), lokal mit `python3 build.py` (braucht Pillow).
- `css/`, `js/`, `fonts/`: Stil, Skripte und Schriften, alles vom eigenen Server.

## Neues Rezept

1. Rezeptblock `<div class="page" id="page-…">` in `quelle.html` anlegen und das Bild ins Hauptverzeichnis legen.
2. Eintrag in der Liste `recipes` ergänzen. `url` ist der Name in der Adresse, z. B. `url:"pulled-pork"`. Danach nicht mehr ändern, sonst brechen geteilte Links.
3. Eingesandtes Rezept: `credit:"@name"` ergänzen, dann erscheint „Rezept von @name“.
4. Herkunftsküche für Google eintragen, z. B. `kueche:"Amerikanisch"`. Stichwörter und Links zu den einzelnen Schritten entstehen beim Bauen von selbst.

## Rezept des Tages

Die Startseite wechselt um Mitternacht deutscher Zeit auf das Rezept, dessen Reel an diesem Tag auf Instagram kommt (`reels/tagesplan.json`). Plan und Videos holt `tagesreel.py` im Ablauf „Rezeptseiten bauen“ schon am Vortag (Repo IGautomation). Eigenes Video: als `reels/<name>.mp4` ablegen, dazu ein Standbild mit gleichem Namen als `.jpg`; der Eintrag beim Rezept entsteht beim Bauen.

`rezepte.json` wird ebenfalls beim Bauen erzeugt und ist die Datenquelle für die Instagram-Automatik.

## Nachgegrillt-Fotos freigeben

In Supabase in der Tabelle `grillbibel_cook_photos` beim Foto `approved` auf `true` setzen.

## Übersichtsseiten

`themen.py` erzeugt `themen/<name>/`, z. B. „Beilagen zum Grillen“. Rezepte erscheinen dort automatisch nach Kategorie und Grillart, die Texte stehen in `themen.py`.

## Pinterest

`pins.py` erzeugt beim Bauen je Rezept ein Hochkantbild (`pins/`) und je Pinnwand einen Feed (`pinterest-fleisch.xml`, `-fisch`, `-beilagen`, `-sossen`), der jeden Tag um ein Rezept wächst. Pinterest macht daraus automatisch Pins (Unternehmenskonto, bestätigte Website, „Auto-publish“).

## Besucherzähler

`js/zaehler.js` erhöht Tagessummen in der Supabase-Tabelle `grillbibel_aufrufe` (keine personenbezogenen Daten). Die Übersicht kommt täglich per Telegram (Repo IGautomation, `grillbibel_einsendungen.py`). Eigene Besuche auslassen: im jeweiligen Browser einmal `https://diegrillbibel.de/?nichtzaehlen` öffnen.

## Eigene Domain

Domain in den GitHub-Pages-Einstellungen eintragen. GitHub legt dabei die Datei `CNAME` an, und alle Adressen werden automatisch umgestellt.
