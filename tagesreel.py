#!/usr/bin/env python3
"""Holt die Videos für das "Rezept des Tages" aus dem Repo IGautomation nach reels/ und pflegt reels/tagesplan.json.

Branch grillbibel-morgen: geplantes Reel, liegt schon am Vortag bereit, damit die Startseite um Mitternacht wechselt.
Branch grillbibel-media/web: das wirklich gepostete Reel; ersetzt den Plan, falls es anders oder verbessert ist.
"""
import datetime, json, os, pathlib, re, urllib.request

ROOT = pathlib.Path(__file__).parent
PLAN = ROOT / 'reels' / 'tagesplan.json'
ROH = 'https://raw.githubusercontent.com/5hitcake/IGautomation/'
QUELLEN = ['grillbibel-media/web/', 'grillbibel-morgen/']  # Gepostetes geht vor Geplantem


def lade(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()


def main():
    plan = json.loads(PLAN.read_text(encoding='utf-8')) if PLAN.exists() else {}
    bekannt = set(re.findall(r'\burl:"([a-z0-9-]+)"', (ROOT / 'quelle.html').read_text(encoding='utf-8')))
    neu, gepostet = False, ''
    for quelle in QUELLEN:
        try:
            e = json.loads(lade(ROH + quelle + 'tag.json'))
            url, tag, stand = e['url'], datetime.date.fromisoformat(e['tag']).isoformat(), str(e['stand'])[:40]
            if quelle == QUELLEN[0]:
                gepostet = tag
            elif tag <= gepostet:
                print('Schon gepostet:', tag)
                continue
            if url not in bekannt:
                print('Unbekanntes Rezept:', quelle)
                continue
            if plan.get(tag) == {'url': url, 'stand': stand} and (ROOT / 'reels' / (url + '.mp4')).exists():
                print('Schon da:', tag, url)
                continue
            dateien = {endung: lade(ROH + quelle + url + endung) for endung in ('.mp4', '.jpg')}
        except (OSError, ValueError, KeyError, TypeError) as fehler:
            print('Nicht ladbar:', quelle, fehler)
            continue
        for endung, inhalt in dateien.items():
            (ROOT / 'reels' / (url + endung)).write_bytes(inhalt)
        plan[tag] = {'url': url, 'stand': stand}
        neu = True
        print('Neu:', tag, url)
    if neu:
        PLAN.write_text(json.dumps({t: plan[t] for t in sorted(plan)[-10:]}, indent=1) + '\n', encoding='utf-8')
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
            f.write('neu=%s\n' % str(neu).lower())


if __name__ == '__main__':
    main()
