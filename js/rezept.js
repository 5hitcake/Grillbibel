/* Verhalten der einzelnen Rezeptseiten (rezepte/<name>/) */
(function(){
  var page = document.querySelector('.page');
  var FAV_KEY = 'grillbibel_favorites';
  function load(){ try{ return JSON.parse(localStorage.getItem(FAV_KEY) || '[]'); }catch(e){ return []; } }
  var btn = document.querySelector('.fav-toggle');
  function paint(){
    var on = load().indexOf(page.id) !== -1;
    btn.classList.toggle('is-fav', on);
    btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    btn.querySelector('.fav-toggle-label').textContent = on ? 'Gemerkt' : 'Merken';
  }
  if(btn){
    paint();
    btn.addEventListener('click', function(){
      var favs = load(), i = favs.indexOf(page.id);
      if(i === -1){ favs.push(page.id); } else { favs.splice(i, 1); }
      try{ localStorage.setItem(FAV_KEY, JSON.stringify(favs)); }catch(e){}
      paint();
    });
  }

  var rp = document.querySelector('.recipe-page');
  var chooser = rp && rp.querySelector('.chooser');
  if(!chooser) return;
  /* method: gas, kohle, dutch oder leer für die Auswahl */
  function show(method){
    var found = false;
    rp.querySelectorAll('.method-panel').forEach(function(p){
      var on = p.getAttribute('data-method') === method;
      p.hidden = !on;
      if(on) found = true;
    });
    chooser.hidden = found;
    var w = rp.querySelector('.rating-widget');
    if(w) w.hidden = !found;
  }
  /* #schritt-gas-3 (Link aus der Google-Suche): passende Grillart zeigen und zum Schritt springen */
  function fromHash(){
    var h = location.hash.slice(1), s = h.match(/^schritt-(\w+)-\d+$/);
    show(s ? s[1] : h);
    var ziel = s && document.getElementById(h);
    if(ziel) ziel.scrollIntoView();
  }
  rp.querySelectorAll('.method-card').forEach(function(card){
    card.addEventListener('click', function(){
      history.pushState(null, '', '#' + card.getAttribute('data-method'));
      fromHash();
      window.scrollTo(0, 0);
    });
  });
  rp.querySelectorAll('[data-back]').forEach(function(b){
    b.addEventListener('click', function(){
      history.pushState(null, '', location.pathname + location.search);
      fromHash();
      window.scrollTo(0, 0);
    });
  });
  window.addEventListener('popstate', fromHash);
  window.addEventListener('hashchange', fromHash);
  fromHash();
})();
