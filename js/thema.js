(function(){
  var btn = document.createElement('button');
  btn.id = 'theme-toggle';
  btn.type = 'button';
  btn.setAttribute('aria-label','Hell-/Dunkelmodus wechseln');
  btn.innerHTML = '<svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.2 4.2l1.4 1.4M18.4 18.4l1.4 1.4M2 12h2M20 12h2M4.2 19.8l1.4-1.4M18.4 5.6l1.4-1.4"/></svg><svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" style="display:none"><path d="M21 12.4A9 9 0 1 1 11.6 3 7 7 0 0 0 21 12.4z"/></svg>';
  document.body.appendChild(btn);
  var sun = btn.querySelector('.icon-sun');
  var moon = btn.querySelector('.icon-moon');
  function currentTheme(){
    var saved = null;
    try{ saved = localStorage.getItem('grillbibel-theme'); }catch(e){}
    if(saved === 'dark' || saved === 'light') return saved;
    return (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) ? 'dark' : 'light';
  }
  function updateIcon(){
    var isDark = currentTheme() === 'dark';
    sun.style.display = isDark ? 'none' : '';
    moon.style.display = isDark ? '' : 'none';
  }
  updateIcon();
  btn.addEventListener('click', function(){
    var next = currentTheme() === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    try{ localStorage.setItem('grillbibel-theme', next); }catch(e){}
    updateIcon();
  });
})();
