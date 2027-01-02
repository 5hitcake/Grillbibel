/* Macht die Seite als App installierbar und bereits geöffnete Rezepte ohne Internet lesbar.
   Immer zuerst aus dem Netz, damit niemand eine alte Fassung sieht; der Speicher hilft nur bei Funkloch oder Ausfall.
   Zum Abschalten: Inhalt durch self.registration.unregister() ersetzen, nicht die Datei löschen. */
var SEITEN = 'grillbibel-seiten-1', BILDER = 'grillbibel-bilder-1';
var HOECHSTENS = { 'grillbibel-seiten-1': 120, 'grillbibel-bilder-1': 150 };

self.addEventListener('install', function(e){
  e.waitUntil(caches.open(SEITEN).then(function(c){ return c.add('/'); }).catch(function(){}).then(function(){ return self.skipWaiting(); }));
});
self.addEventListener('activate', function(e){
  e.waitUntil(caches.keys().then(function(namen){
    return Promise.all(namen.filter(function(n){ return n.indexOf('grillbibel-') === 0 && !HOECHSTENS[n]; }).map(function(n){ return caches.delete(n); }));
  }).then(function(){ return self.clients.claim(); }));
});

function merken(name, anfrage, antwort){
  return caches.open(name).then(function(c){
    return c.put(anfrage, antwort).then(function(){ return c.keys(); }).then(function(alle){
      var zuviel = alle.filter(function(a){ return new URL(a.url).pathname !== '/'; });
      return Promise.all(zuviel.slice(0, Math.max(0, zuviel.length - HOECHSTENS[name])).map(function(a){ return c.delete(a); }));
    });
  }).catch(function(){});
}

self.addEventListener('fetch', function(e){
  var r = e.request, u = new URL(r.url);
  if(r.method !== 'GET' || u.origin !== location.origin || r.headers.has('range') || /\.(mp4|xml|json)$/.test(u.pathname)) return;
  var name = /\.(jpe?g|png|webp|svg|ico)$/.test(u.pathname) ? BILDER : SEITEN;
  /* Seiten ohne ?fbclid=... usw. ablegen, sonst läge jede Seite mehrfach im Speicher */
  var ablage = r.mode === 'navigate' ? u.origin + u.pathname : r.url.split('#')[0];
  function gespeichert(){ return caches.match(ablage); }
  e.respondWith(fetch(r).then(function(a){
    if(a.ok && a.status === 200 && !a.redirected) e.waitUntil(merken(name, ablage, a.clone()));
    if(a.status >= 500) return gespeichert().then(function(alt){ return alt || a; });
    return a;
  }, function(fehler){
    return gespeichert().then(function(alt){
      if(alt) return alt;
      if(r.mode === 'navigate') return new Response('<!DOCTYPE html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Offline | Grillbibel</title>' +
        '<body style="margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#1c140d;color:#f1e4d0;font-family:Georgia,serif;text-align:center;padding:24px;box-sizing:border-box">' +
        '<div><p style="font-size:48px;margin:0">🔥</p><h1 style="font-size:24px">Gerade kein Internet</h1><p>Rezepte, die du schon einmal geöffnet hast, kannst du trotzdem lesen.</p><p><a style="color:#ff6b35" href="/">Zur Startseite</a></p></div>',
        { status:503, headers:{ 'Content-Type':'text/html; charset=utf-8' } });
      throw fehler;
    });
  }));
});
