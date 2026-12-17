(function(){
    var sun  = document.getElementById('themeIconSun');
    var moon = document.getElementById('themeIconMoon');
    var btn  = document.getElementById('themeToggle');
    function apply(t) {
        document.documentElement.setAttribute('data-theme', t);
        if (t === 'light') { if(sun) sun.style.display=''; if(moon) moon.style.display='none'; }
        else               { if(sun) sun.style.display='none'; if(moon) moon.style.display=''; }
        var meta = document.querySelector('meta[name="theme-color"]');
        if (meta) meta.setAttribute('content', t === 'light' ? '#f8fafc' : '#1e1b4b');
    }
    apply(localStorage.getItem('theme') || 'dark');
    if (btn) btn.addEventListener('click', function(){
        var cur = document.documentElement.getAttribute('data-theme') || 'dark';
        var next = cur === 'dark' ? 'light' : 'dark';
        localStorage.setItem('theme', next); apply(next);
    });
    var dtEl = document.getElementById('datetimeDisplay');
    function tick() {
        if (!dtEl) return;
        var lang = window.LANG || 'fa';
        var d = new Date();
        try {
            if (lang === 'fa') dtEl.textContent = new Intl.DateTimeFormat('fa-IR-u-ca-persian',{dateStyle:'full',timeStyle:'short'}).format(d);
            else               dtEl.textContent = new Intl.DateTimeFormat('en-US',{dateStyle:'full',timeStyle:'short'}).format(d);
        } catch(e) { dtEl.textContent = d.toLocaleString(); }
    }
    tick(); setInterval(tick, 30000);
})();
