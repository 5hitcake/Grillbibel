(function(){
  var SUPABASE_URL = 'https://lecciiekoeprcihwnquy.supabase.co';
  var SUPABASE_KEY = 'sb_publishable_Ci5wrxnimzEsOshQfXVaDA_QM4YRZGq';
  var sb = (window.supabase && window.supabase.createClient) ? window.supabase.createClient(SUPABASE_URL, SUPABASE_KEY) : null;
  window.grillbibelSupabase = sb;

  window.grillbibelRatingSummary = {};

  function getVisitorId(){
    var key = 'grillbibel_visitor_id';
    try{
      var id = localStorage.getItem(key);
      if(!id){
        id = (window.crypto && crypto.randomUUID) ? crypto.randomUUID() : (Date.now() + '-' + Math.random().toString(36).slice(2));
        localStorage.setItem(key, id);
      }
      return id;
    }catch(e){ return 'anon-' + Date.now() + '-' + Math.random().toString(36).slice(2); }
  }
  var visitorId = getVisitorId();

  function getMyRatings(){
    try{ return JSON.parse(localStorage.getItem('grillbibel_my_ratings') || '{}'); }catch(e){ return {}; }
  }
  function setMyRating(slug, val){
    try{
      var r = getMyRatings();
      r[slug] = val;
      localStorage.setItem('grillbibel_my_ratings', JSON.stringify(r));
    }catch(e){}
  }

  function updateWidget(slug){
    var s = window.grillbibelRatingSummary[slug];
    var mine = getMyRatings()[slug] || 0;
    document.querySelectorAll('.rating-widget[data-recipe="' + slug + '"]').forEach(function(w){
      w.querySelectorAll('.rating-star').forEach(function(star){
        var v = parseInt(star.getAttribute('data-star'), 10);
        star.classList.toggle('is-filled', v <= mine);
      });
      var sumEl = w.querySelector('.rating-summary');
      if(sumEl){
        sumEl.textContent = (s && s.count > 0)
          ? (s.avg.toFixed(1) + ' ★ (' + s.count + ' Bewertung' + (s.count === 1 ? '' : 'en') + ')')
          : 'Noch keine Bewertungen — sei die/der Erste!';
      }
    });
  }

  function submitRating(slug, val){
    setMyRating(slug, val);
    updateWidget(slug);
    if(!sb) return;
    sb.rpc('grillbibel_rate', { p_slug: slug, p_visitor: visitorId, p_rating: val })
      .then(function(){ return sb.from('grillbibel_rating_summary').select('*').eq('recipe_slug', slug).maybeSingle(); })
      .then(function(res){
        if(res && res.data){
          window.grillbibelRatingSummary[slug] = { avg: Number(res.data.avg_rating), count: Number(res.data.rating_count) };
        }
        updateWidget(slug);
        if(window.grillbibelRender) window.grillbibelRender();
      })
      .catch(function(){});
  }

  function buildWidget(slug){
    var wrap = document.createElement('div');
    wrap.className = 'rating-widget';
    wrap.setAttribute('data-recipe', slug);
    var starsRow = document.createElement('div');
    starsRow.className = 'rating-stars';
    starsRow.setAttribute('role', 'group');
    starsRow.setAttribute('aria-label', 'Rezept bewerten');
    for(var i = 5; i >= 1; i--){
      (function(i){
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'rating-star';
        b.setAttribute('data-star', i);
        b.setAttribute('aria-label', i + ' Stern' + (i === 1 ? '' : 'e'));
        b.textContent = '★';
        b.addEventListener('click', function(e){ e.stopPropagation(); submitRating(slug, i); });
        starsRow.appendChild(b);
      })(i);
    }
    var sumEl = document.createElement('span');
    sumEl.className = 'rating-summary';
    sumEl.textContent = 'Noch keine Bewertungen — sei die/der Erste!';
    wrap.appendChild(starsRow);
    wrap.appendChild(sumEl);
    return wrap;
  }

  document.querySelectorAll('.recipe-page[data-recipe]').forEach(function(rp){
    var slug = rp.getAttribute('data-recipe');
    if(rp.querySelector('.rating-widget')) return;
    var widget = buildWidget(slug);
    if(rp.querySelector('.chooser')){ widget.hidden = true; }
    rp.insertBefore(widget, rp.firstChild);
  });

  if(sb){
    sb.from('grillbibel_rating_summary').select('*').then(function(res){
      if(res && res.data){
        res.data.forEach(function(row){
          window.grillbibelRatingSummary[row.recipe_slug] = { avg: Number(row.avg_rating), count: Number(row.rating_count) };
        });
      }
      document.querySelectorAll('.rating-widget').forEach(function(w){ updateWidget(w.getAttribute('data-recipe')); });
      if(window.grillbibelRender) window.grillbibelRender();
    }).catch(function(){});
  }
})();
