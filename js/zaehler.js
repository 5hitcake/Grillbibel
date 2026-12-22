/* Anonymer Besucherzähler: erhöht nur Tagessummen (Seite, Herkunft, Klick auf Partnerlink).
   Keine Cookies, keine Kennung. Eigene Besuche auslassen: einmal /?nichtzaehlen öffnen, zurück mit /?zaehlen */
(function(){
  var URL_ = 'https://lecciiekoeprcihwnquy.supabase.co/rest/v1/rpc/grillbibel_zaehlen';
  var KEY = 'sb_publishable_Ci5wrxnimzEsOshQfXVaDA_QM4YRZGq';
  var ua = navigator.userAgent || '';
  var aus = false;
  try{
    if(/[?&]nichtzaehlen\b/.test(location.search)){
      localStorage.setItem('grillbibel_nicht_zaehlen', '1');
      alert('Besuche mit diesem Browser werden nicht mehr mitgezählt.');
    } else if(/[?&]zaehlen\b/.test(location.search)){ localStorage.removeItem('grillbibel_nicht_zaehlen'); }
    aus = !!localStorage.getItem('grillbibel_nicht_zaehlen');
  }catch(e){}
  if(location.hostname !== 'diegrillbibel.de' || navigator.webdriver || /bot|crawl|spider|preview|headless|lighthouse/i.test(ua)) aus = true;

  function zaehle(art, ziel){
    if(aus || !ziel) return;
    try{
      fetch(URL_, { method:'POST', keepalive:true, credentials:'omit',
        headers:{ 'Content-Type':'application/json', apikey:KEY },
        body:JSON.stringify({ p_art:art, p_ziel:ziel }) }).catch(function(){});
    }catch(e){}
  }

  function herkunft(){
    var host = '';
    try{ host = document.referrer ? new URL(document.referrer).hostname : ''; }catch(e){}
    if(host.replace(/^www\./, '') === location.hostname) return '';
    var wo = host + ' ' + ua;
    if(/instagram/i.test(wo)) return 'instagram';
    if(/tiktok|musical_ly|bytedance/i.test(wo)) return 'tiktok';
    if(/(^|\.)(google|bing|duckduckgo|ecosia|yahoo|startpage|qwant)\./i.test(host)) return 'suche';
    return host ? 'andere' : 'direkt';
  }

  var rezept = location.pathname.match(/\/rezepte\/([a-z0-9-]+)\//);
  var thema = location.pathname.match(/\/themen\/([a-z0-9-]+)\//);
  zaehle('seite', rezept ? rezept[1] : thema ? 'thema-' + thema[1] : (location.hash === '#page-produkte' ? 'empfehlungen' : 'start'));
  var nav = performance.getEntriesByType ? performance.getEntriesByType('navigation')[0] : null;
  if(!nav || nav.type === 'navigate') zaehle('besuch', herkunft());

  window.grillbibelZaehle = zaehle;
  function shop(e){
    if(e.type === 'auxclick' && e.button !== 1) return;
    var a = e.target.closest && e.target.closest('a[rel~="sponsored"]');
    if(!a) return;
    var ziel = decodeURIComponent(a.href).split('#')[0].replace(/\/+$/, '').split('/').pop();
    zaehle('shop', ziel.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60));
  }
  document.addEventListener('click', shop);
  document.addEventListener('auxclick', shop);
})();
