(() => {
    const overlay  = document.getElementById('studyOverlay');
    const flying   = document.getElementById('flyingCard');
    const progress = document.getElementById('progress');
    if (!overlay) return;
    let queue = [], answered = 0, continuous = false, adminMode = false;
    const getCsrf = () => { const m = document.cookie.match(/csrftoken=([^;]+)/); return m ? m[1] : ''; };
    const esc = (s) => { const d = document.createElement('div'); d.textContent = s; return d.innerHTML; };
    const ipaHtml = (s) => esc(s)
        .replace(/ˈ/g, '<span class="ipa-stress">ˈ</span>')
        .replace(/ˌ/g, '<span class="ipa-secondary">ˌ</span>');
    const pronHtml = (phonetic, audio) => {
        phonetic = phonetic || {}; audio = audio || {};
        const chips = [];
        const buttons = [];
        const labels = { us: 'US', uk: 'UK', de: 'DE' };
        const titles = {
            us: window.I18N && window.I18N.playUs,
            uk: window.I18N && window.I18N.playUk,
            de: window.I18N && window.I18N.playDe,
            custom: window.I18N && window.I18N.playCustom
        };
        const ipaHint = (window.I18N && window.I18N.ipaHint) || '';
        Object.keys(labels).forEach(accent => {
            if (phonetic[accent]) {
                chips.push(`<span class="phonetic-chip" title="${esc(ipaHint)}"><span class="phonetic-accent">${labels[accent]}</span> /${ipaHtml(phonetic[accent])}/</span>`);
            }
            if (audio[accent]) {
                buttons.push(`<button type="button" class="pronounce-btn" data-audio="${esc(audio[accent])}" title="${esc(titles[accent] || '')}" aria-label="${esc(titles[accent] || '')}">🔊 <span>${labels[accent]}</span></button>`);
            }
        });
        if (Object.keys(labels).some(accent => phonetic[accent])) {
            const intonation = (window.I18N && window.I18N.intonation) || 'Intonation';
            const intonationHint = (window.I18N && window.I18N.intonationHint) || '';
            chips.push(`<span class="phonetic-chip intonation-chip" title="${esc(intonationHint)}">🎵 ${esc(intonation)}</span>`);
        }
        if (audio.custom) {
            const customLabel = (window.I18N && window.I18N.customAudio) || 'Custom';
            buttons.push(`<button type="button" class="pronounce-btn is-custom" data-audio="${esc(audio.custom)}" title="${esc(titles.custom || '')}" aria-label="${esc(titles.custom || '')}">🔊 <span>${esc(customLabel)}</span></button>`);
        }
        if (!chips.length && !buttons.length) return '';
        return `<div class="pronunciation" dir="ltr">${chips.join('')}${buttons.join('')}</div>`;
    };
    const boxCenter = (n) => {
        const el = document.querySelector(`[data-box-index="${n}"]`);
        if (!el) return { x: innerWidth/2, y: innerHeight/2 };
        const r = el.getBoundingClientRect();
        return { x: r.left + r.width/2, y: r.top + r.height/2 };
    };
    const dueUrl = () => window.BOX_ID ? `/api/due/?lb=${window.BOX_ID}` : '/api/due/';
    const boxesUrl = () => window.BOX_ID ? `/api/boxes/?lb=${window.BOX_ID}` : '/api/boxes/';
    async function startSession(boxFilter=null) {
        const res = await fetch(dueUrl()); const data = await res.json();
        let cards = data.cards;
        if (boxFilter) cards = cards.filter(c => c.box === +boxFilter);
        if (!cards.length) return;
        queue = cards; answered = 0; continuous = false; adminMode = false;
        overlay.classList.add('active'); nextCard();
    }
    async function startAdminBox(box) {
        const res = await fetch(`/api/due/?admin=1&box=${box}`); const data = await res.json();
        if (!data.cards.length) return;
        queue = data.cards; answered = 0; continuous = false; adminMode = true;
        overlay.classList.add('active'); nextCard();
    }
    async function startContinuousAdmin() {
        const res = await fetch('/api/due/?admin=1'); const data = await res.json();
        if (!data.cards.length) return;
        queue = data.cards; answered = 0; continuous = true; adminMode = true;
        overlay.classList.add('active'); nextCard();
    }
    async function nextCard() {
        if (!queue.length) {
            progress.innerHTML = `<div class="session-done">✨ ${answered}</div>`;
            setTimeout(() => { overlay.classList.remove('active'); flying.innerHTML=''; location.reload(); }, 1800);
            return;
        }
        progress.innerHTML = `${answered+1} / ${answered+queue.length}`;
        await flyIn(queue.shift());
    }
    async function flyIn(card) {
        const start = boxCenter(card.box);
        flying.innerHTML = '';
        flying.style.transition = 'none';
        flying.style.left = start.x+'px'; flying.style.top = start.y+'px';
        flying.style.transform = 'translate(-50%,-50%) scale(0.15)';
        flying.style.opacity = '0';
        await new Promise(r => setTimeout(r, 20));
        flying.style.transition = 'all 0.7s cubic-bezier(0.34,1.56,0.64,1)';
        flying.style.left = '50vw'; flying.style.top = '50vh';
        flying.style.transform = 'translate(-50%,-50%) scale(1)';
        flying.style.opacity = '1';
        await new Promise(r => setTimeout(r, 720));
        showCard(card);
    }
    function showCard(card) {
        flying.innerHTML = `
            <button type="button" class="card-edit-btn" data-action="edit" title="${esc((window.I18N && window.I18N.editLabel) || 'Edit')}" aria-label="${esc((window.I18N && window.I18N.editLabel) || 'Edit')}">✏️</button>
            <div class="card-inner" id="cardInner">
                <div class="card-face card-front"><div class="card-label">Q</div><div class="card-text">${esc(card.front)}</div>${pronHtml(card.front_phonetic, card.front_audio)}</div>
                <div class="card-face card-back"><div class="card-label">A</div><div class="card-text">${esc(card.back)}</div>${pronHtml(card.back_phonetic, card.back_audio)}</div>
            </div>
            <div class="card-hint" id="cardHint">👆</div>
            <div class="card-actions hidden" id="cardActions">
                <button class="btn-wrong" data-action="wrong">✗</button>
                <button class="btn-correct" data-action="correct">✓</button>
            </div>`;
        const inner = flying.querySelector('#cardInner');
        const hint = flying.querySelector('#cardHint');
        const actions = flying.querySelector('#cardActions');
        let flipped = false;
        const flip = () => { flipped=!flipped; inner.classList.toggle('flipped', flipped); hint.classList.toggle('hidden', flipped); actions.classList.toggle('hidden', !flipped); };
        flying.onclick = (e) => {
            const editBtn = e.target.closest('[data-action="edit"]');
            if (editBtn) { e.stopPropagation(); openEditor(card); return; }
            if (!e.target.closest('button')) flip();
        };
        actions.querySelector('[data-action="correct"]').onclick = e => { e.stopPropagation(); answer(card, true); };
        actions.querySelector('[data-action="wrong"]').onclick   = e => { e.stopPropagation(); answer(card, false); };
    }
    let editorEl = null;
    function ensureEditor() {
        if (editorEl) return editorEl;
        const I = window.I18N || {};
        editorEl = document.createElement('div');
        editorEl.className = 'modal-backdrop study-editor';
        editorEl.innerHTML = `
            <div class="modal-box" role="dialog" aria-modal="true">
                <h3 class="modal-title">✏️ ${esc(I.editLabel || 'Edit')}</h3>
                <div class="form-group">
                    <label>${esc(I.frontLabel || 'Front')}</label>
                    <textarea name="front" rows="3" required></textarea>
                </div>
                <div class="form-group">
                    <label>${esc(I.backLabel || 'Back')}</label>
                    <textarea name="back" rows="3" required></textarea>
                </div>
                <div class="form-group">
                    <label>${esc(I.languageLabel || 'Language')}</label>
                    <select name="language" class="text-input">
                        <option value="en">English</option>
                        <option value="de">German</option>
                        <option value="fa">Persian</option>
                    </select>
                </div>
                <div class="modal-actions">
                    <button type="button" class="btn-secondary" data-editor-cancel>${esc(I.cancel || 'Cancel')}</button>
                    <button type="button" class="btn-primary" data-editor-save>${esc(I.saveChanges || 'Save')}</button>
                </div>
            </div>`;
        document.body.appendChild(editorEl);
        editorEl.querySelector('[data-editor-cancel]').onclick = closeEditor;
        editorEl.querySelector('[data-editor-save]').onclick = () => {
            if (editorEl && editorEl._card) saveEditor(editorEl._card);
        };
        editorEl.addEventListener('click', (e) => {
            if (e.target === editorEl) closeEditor();
        });
        return editorEl;
    }
    function openEditor(card) {
        const el = ensureEditor();
        el._card = card;
        el.querySelector('[name="front"]').value = card.front;
        el.querySelector('[name="back"]').value = card.back;
        el.querySelector('[name="language"]').value = card.language || 'en';
        el.classList.add('active');
        el.querySelector('[name="front"]').focus();
    }
    function closeEditor() {
        if (editorEl) editorEl.classList.remove('active');
    }
    async function saveEditor(card) {
        const el = ensureEditor();
        const front = el.querySelector('[name="front"]').value.trim();
        const back = el.querySelector('[name="back"]').value.trim();
        const language = el.querySelector('[name="language"]').value;
        if (!front || !back) return;
        const saveBtn = el.querySelector('[data-editor-save]');
        saveBtn.disabled = true;
        try {
            const res = await fetch(`/card/${card.id}/edit/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrf()
                },
                body: JSON.stringify({ front, back, language }),
            });
            if (!res.ok) {
                let msg = (window.I18N && window.I18N.notDue) || 'Error';
                try { const err = await res.json(); msg = err.message || msg; } catch (e) {}
                alert(msg);
                return;
            }
            const data = await res.json();
            if (data.card) Object.assign(card, data.card);
            closeEditor();
            showCard(card);
        } finally {
            saveBtn.disabled = false;
        }
    }
    async function answer(card, correct) {
        flying.querySelectorAll('button').forEach(b => b.disabled = true);
        const res = await fetch(`/api/answer/${card.id}/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrf() },
            body: JSON.stringify({ correct, admin: adminMode }),
        });
        if (!res.ok) {
            let msg = window.I18N && window.I18N.notDue;
            try { const err = await res.json(); msg = err.message || msg; } catch (e) {}
            if (msg) alert(msg);
            nextCard(); return;
        }
        const data = await res.json();
        if (continuous && data.box < 5) queue.unshift({ ...card, box: data.box });
        const target = boxCenter(data.box);
        flying.style.transition = 'all 0.7s cubic-bezier(0.34,1.56,0.64,1)';
        flying.style.left = target.x+'px'; flying.style.top = target.y+'px';
        flying.style.transform = 'translate(-50%,-50%) scale(0.15)';
        flying.style.opacity = '0';
        await new Promise(r => setTimeout(r, 720));
        flying.innerHTML = '';
        answered++; updateBoxCounts(); nextCard();
    }
    async function updateBoxCounts() {
        try {
            const res = await fetch(boxesUrl()); const data = await res.json();
            for (const [i, b] of Object.entries(data.boxes)) {
                const el = document.querySelector(`[data-box-index="${i}"]`);
                if (!el) continue;
                el.setAttribute('data-due', b.due);
                const dn = el.querySelector('.due-num'); const tn = el.querySelector('.total-num');
                if (dn) dn.textContent = b.due; if (tn) tn.textContent = '/ ' + b.total;
                const btn = el.querySelector('.box-btn');
                if (btn) { if (b.due === 0) { btn.disabled = true; btn.textContent = '—'; } else { btn.disabled = false; btn.textContent = `(${b.due})`; } }
            }
        } catch(e) {}
    }
    document.querySelectorAll('.box-btn[data-start]').forEach(btn => btn.addEventListener('click', () => startSession(btn.dataset.start)));
    const startAll = document.getElementById('startAll');
    if (startAll) startAll.addEventListener('click', () => startSession());
    document.querySelectorAll('.admin-box-btn').forEach(btn => btn.addEventListener('click', () => startAdminBox(btn.dataset.adminBox)));
    const contBtn = document.getElementById('startContinuous');
    if (contBtn) contBtn.addEventListener('click', startContinuousAdmin);
    document.addEventListener('keydown', e => {
        if (e.key === 'Escape' && editorEl && editorEl.classList.contains('active')) { closeEditor(); return; }
        if (e.key === 'Escape' && overlay.classList.contains('active')) { overlay.classList.remove('active'); flying.innerHTML=''; location.reload(); }
    });
})();
