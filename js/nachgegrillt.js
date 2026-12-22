/* ---------- Nachgegrillt: Fotos aus der Community (sichtbar erst nach Freigabe) ---------- */
(function(){
  var sb = window.grillbibelSupabase;
  if(!sb) return;
  var BUCKET = 'grillbibel-nachgegrillt';
  var loaded = {};

  function el(tag, cls, text){
    var n = document.createElement(tag);
    if(cls) n.className = cls;
    if(text) n.textContent = text;
    return n;
  }
  /* Verkleinert das Foto und entfernt dabei Metadaten wie den Aufnahmeort */
  function shrink(file){
    return new Promise(function(resolve, reject){
      var url = URL.createObjectURL(file);
      var img = new Image();
      img.onload = function(){
        var f = Math.min(1, 1400 / Math.max(img.naturalWidth, img.naturalHeight));
        var c = document.createElement('canvas');
        c.width = Math.round(img.naturalWidth * f);
        c.height = Math.round(img.naturalHeight * f);
        c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
        URL.revokeObjectURL(url);
        c.toBlob(function(b){ b ? resolve(b) : reject(new Error('Bild')); }, 'image/jpeg', 0.85);
      };
      img.onerror = function(){ URL.revokeObjectURL(url); reject(new Error('Bild')); };
      img.src = url;
    });
  }

  function build(rp){
    var slug = rp.getAttribute('data-recipe');
    var sec = el('section', 'cook-section');
    sec.appendChild(el('h2', 'h', 'Nachgegrillt'));
    sec.appendChild(el('p', '', 'Ausprobiert? Zeig dein Ergebnis. Dein Foto erscheint hier, sobald wir es freigegeben haben.'));
    var grid = el('div', 'cook-grid'); grid.hidden = true;
    var open = el('button', 'submit-card-cta', 'Foto zeigen'); open.type = 'button';
    var form = el('form', 'submit-form'); form.hidden = true;
    form.innerHTML =
      '<div class="submit-form-field"><label for="cookFile-'+slug+'">Dein Foto</label><input type="file" id="cookFile-'+slug+'" accept="image/*" required></div>' +
      '<div class="submit-form-row">' +
        '<div class="submit-form-field"><label for="cookName-'+slug+'">Name oder Instagram <span class="submit-form-hint">optional, wird veröffentlicht</span></label><input type="text" id="cookName-'+slug+'" maxlength="80" placeholder="@deinname"></div>' +
        '<div class="submit-form-field"><label for="cookText-'+slug+'">Kommentar <span class="submit-form-hint">optional</span></label><input type="text" id="cookText-'+slug+'" maxlength="300" placeholder="Wie ist es geworden?"></div>' +
      '</div>' +
      '<label class="submit-form-check"><input type="checkbox" required><span>Das Foto ist von mir. Die Grillbibel darf es auf der Website und auf Instagram veröffentlichen, zusammen mit Name und Kommentar.</span></label>' +
      '<div class="submit-form-actions"><button type="submit" class="submit-card-cta">Foto senden</button><button type="button" class="submit-form-cancel">Abbrechen</button></div>';
    var status = el('p', 'submit-form-status'); status.hidden = true; status.setAttribute('role', 'status');
    [grid, open, form, status].forEach(function(n){ sec.appendChild(n); });
    rp.appendChild(sec);

    function say(msg, bad){ status.textContent = msg; status.hidden = false; status.className = 'submit-form-status ' + (bad ? 'is-error' : 'is-ok'); }
    function close(){ form.hidden = true; open.hidden = false; }
    open.addEventListener('click', function(){ open.hidden = true; form.hidden = false; status.hidden = true; });
    form.querySelector('.submit-form-cancel').addEventListener('click', function(){ close(); status.hidden = true; });
    form.addEventListener('submit', function(e){
      e.preventDefault();
      var file = form.querySelector('input[type=file]').files[0];
      var send = form.querySelector('[type=submit]');
      if(!file) return;
      var path = slug + '/' + Date.now() + '-' + Math.random().toString(36).slice(2) + '.jpg';
      send.disabled = true;
      say('Wird gesendet ...', false);
      shrink(file).then(function(blob){
        return sb.storage.from(BUCKET).upload(path, blob, { contentType:'image/jpeg' });
      }).then(function(res){
        if(res.error) throw res.error;
        return sb.from('grillbibel_cook_photos').insert({
          recipe_slug: slug,
          author_name: document.getElementById('cookName-' + slug).value.trim() || null,
          comment: document.getElementById('cookText-' + slug).value.trim() || null,
          file_path: path,
          publish_consent: true
        });
      }).then(function(res){
        if(res.error) throw res.error;
        form.reset(); close();
        say('Danke! Dein Foto ist angekommen und erscheint nach der Freigabe.', false);
      }).catch(function(err){
        say(err && err.message === 'Bild' ? 'Dieses Bildformat lässt sich nicht lesen. Bitte nimm ein JPG oder PNG.' : 'Senden hat leider nicht geklappt. Bitte versuch es noch mal.', true);
      }).then(function(){ send.disabled = false; });
    });
    return grid;
  }

  window.grillbibelLoadPhotos = function(pageId){
    var rp = document.querySelector('#' + pageId + ' .recipe-page[data-recipe]');
    if(!rp || loaded[pageId]) return;
    loaded[pageId] = true;
    var grid = build(rp);
    sb.from('grillbibel_cook_photos').select('author_name,comment,file_path').eq('recipe_slug', rp.getAttribute('data-recipe')).order('created_at', { ascending:false }).limit(24).then(function(res){
      var rows = (res && res.data) || [];
      if(!rows.length) return;
      return sb.storage.from(BUCKET).createSignedUrls(rows.map(function(r){ return r.file_path; }), 3600).then(function(signed){
        ((signed && signed.data) || []).forEach(function(u, i){
          if(!u.signedUrl) return;
          var r = rows[i], fig = el('figure'), img = el('img');
          img.src = u.signedUrl; img.loading = 'lazy';
          img.alt = 'Nachgegrillt' + (r.author_name ? ' von ' + r.author_name : '');
          fig.appendChild(img);
          var cap = [r.author_name, r.comment].filter(Boolean).join(': ');
          if(cap) fig.appendChild(el('figcaption', '', cap));
          grid.appendChild(fig);
          grid.hidden = false;
        });
      });
    }).catch(function(){});
  };

  var current = document.querySelector('.page:not([hidden])');
  if(current) window.grillbibelLoadPhotos(current.id);
})();
