/* "Als App installieren": Knopf auf jeder Seite und einmaliger Hinweis am unteren Rand.
   Android und Computer bekommen das Installationsfenster des Browsers, iPhone und Instagram/TikTok eine kurze Anleitung. */
(function(){
  if('serviceWorker' in navigator && window.isSecureContext) navigator.serviceWorker.register('/sw.js').catch(function(){});

  var ua = navigator.userAgent || '';
  var ios = /iphone|ipad|ipod/i.test(ua) || (/macintosh/i.test(ua) && navigator.maxTouchPoints > 1);
  var android = /android/i.test(ua);
  var inApp = /instagram|tiktok|musical_ly|bytedance|fban|fbav|pinterest/i.test(ua);
  if(navigator.standalone || (window.matchMedia && matchMedia('(display-mode: standalone)').matches)) return;

  var KEY = 'grillbibel_app_hinweis', SEITEN = 'grillbibel_app_seiten';
  function lies(k){ try{ return localStorage.getItem(k); }catch(e){ return 'x'; } }
  function setze(k, v){ try{ localStorage.setItem(k, v); }catch(e){} }

  var fenster = null, hinweis = null, fertig = false;
  var karten = document.querySelectorAll('[data-app-karte]');
  function zeigeKnoepfe(an){ karten.forEach(function(k){ k.hidden = !an; }); }
  if(ios || android) zeigeKnoepfe(true);

  function el(html){ var d = document.createElement('div'); d.innerHTML = html; return d.firstChild; }

  function anleitung(){
    var schritte = inApp
      ? ['Tippe oben rechts auf <b>⋯</b>', 'Wähle <b>Im Browser öffnen</b>', 'Tippe dort unter <b>Hol dir die App</b> noch einmal auf <b>Installieren</b>']
      : ios
        ? ['Tippe auf das <b>Teilen</b>-Symbol <span class="app-teilen" aria-hidden="true"></span><br><small>Nicht zu sehen? Dann zuerst auf <b>⋯</b> tippen.</small>', 'Wähle <b>Zum Home-Bildschirm</b><br><small>Dafür eventuell etwas nach unten scrollen.</small>', 'Tippe auf <b>Hinzufügen</b>']
        : ['Öffne das Menü deines Browsers <b>⋮</b>', 'Wähle <b>App installieren</b> oder <b>Zum Startbildschirm hinzufügen</b>', 'Mit <b>Installieren</b> bestätigen'];
    var d = el('<dialog class="app-dialog" aria-labelledby="appTitel"><h2 class="h" id="appTitel">Grillbibel als App</h2><ol>' +
      schritte.map(function(s){ return '<li><div>' + s + '</div></li>'; }).join('') +
      '</ol><button type="button" class="submit-card-cta">Alles klar</button></dialog>');
    document.body.appendChild(d);
    d.addEventListener('close', function(){ d.remove(); });
    d.addEventListener('click', function(e){ if(e.target === d || e.target.closest('button')) d.close(); });
    d.showModal();
  }
  function installieren(){
    weg();
    if(!fenster) return anleitung();
    var f = fenster; fenster = null;
    f.prompt();
  }
  function weg(){ if(hinweis){ hinweis.remove(); hinweis = null; setze(KEY, String(Date.now())); } }

  /* Hinweis erst ab der zweiten geöffneten Seite, nach "Nein" 90 Tage Ruhe */
  function zeigeHinweis(){
    var zuletzt = Number(lies(KEY)) || 0;
    if(fertig || hinweis || inApp || lies(KEY) === 'x' || Date.now() - zuletzt < 90 * 864e5 || Number(lies(SEITEN)) < 2) return;
    if(!fenster && !ios) return;
    hinweis = el('<div class="app-hinweis" role="region" aria-label="App installieren"><img src="/favicon-192.png" alt="" width="44" height="44">' +
      '<p><b>Hol dir die App</b><span>Kostenlos, ohne Store</span></p>' +
      '<button type="button" class="submit-card-cta">Installieren</button><button type="button" class="app-zu" aria-label="Hinweis schließen">×</button></div>');
    hinweis.querySelector('.submit-card-cta').addEventListener('click', installieren);
    hinweis.querySelector('.app-zu').addEventListener('click', weg);
    document.body.appendChild(hinweis);
  }

  setze(SEITEN, String(Math.min(9, (Number(lies(SEITEN)) || 0) + 1)));
  document.addEventListener('click', function(e){ if(e.target.closest && e.target.closest('[data-app-installieren]')) installieren(); });
  window.addEventListener('beforeinstallprompt', function(e){ e.preventDefault(); fenster = e; zeigeKnoepfe(true); });
  window.addEventListener('appinstalled', function(){ fertig = true; fenster = null; weg(); zeigeKnoepfe(false); setze(KEY, String(Date.now())); });
  setTimeout(zeigeHinweis, 8000);
})();
