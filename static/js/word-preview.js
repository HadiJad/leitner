/* Live pronunciation preview for the New-card form.
 *
 * As soon as the user types an English (or German) word, ask the server for
 * phonetics + US/UK (DE) audio.  The server downloads human recordings when
 * online and falls back to espeak-ng, storing everything locally, so the same
 * audio is reused when the card is saved.
 */
(() => {
    const boxes = Array.from(document.querySelectorAll('[data-preview-input]'));
    if (!boxes.length) return;

    const langSel = document.getElementById('cardLanguage');
    const timers = new WeakMap();
    const controllers = new WeakMap();
    const LATIN_RE = /[A-Za-z\u00c0-\u024f]/;
    const ACCENTS = ['us', 'uk', 'de'];

    const esc = (value) => {
        const d = document.createElement('div');
        d.textContent = value == null ? '' : String(value);
        return d.innerHTML;
    };
    const ipaHtml = (value) => esc(value)
        .replace(/ˈ/g, '<span class="ipa-stress">ˈ</span>')
        .replace(/ˌ/g, '<span class="ipa-secondary">ˌ</span>');

    function inputFor(box) {
        return document.getElementById(box.dataset.previewInput);
    }

    function hide(box) {
        box.hidden = true;
        box.dataset.renderedWord = '';
        box.dataset.renderedLang = '';
    }

    function setBody(box, html) {
        const body = box.querySelector('.word-preview-body');
        if (body) body.innerHTML = html;
    }

    function sourceLabel(box, source) {
        if (source === 'online') return box.dataset.online || '';
        if (source === 'offline') return box.dataset.offline || '';
        return '';
    }

    function playTitle(box, accent) {
        if (accent === 'us') return box.dataset.playUs || '';
        if (accent === 'uk') return box.dataset.playUk || '';
        return box.dataset.playDe || '';
    }

    function render(box, data) {
        const phonetic = data.phonetic || {};
        const audio = data.audio || {};
        const chips = [];
        const buttons = [];

        ACCENTS.forEach((accent) => {
            if (phonetic[accent]) {
                chips.push(
                    `<span class="phonetic-chip" title="${esc(box.dataset.ipaHint)}">`
                    + `<span class="phonetic-accent">${accent.toUpperCase()}</span> `
                    + `/${ipaHtml(phonetic[accent])}/</span>`);
            }
            if (audio[accent]) {
                const title = playTitle(box, accent);
                buttons.push(
                    `<button type="button" class="pronounce-btn" `
                    + `data-audio="${esc(audio[accent])}" `
                    + `title="${esc(title)}" aria-label="${esc(title)}">`
                    + `🔊 <span>${accent.toUpperCase()}</span></button>`);
            }
        });
        if (chips.length && data.intonation && box.dataset.intonation) {
            chips.push(
                `<span class="phonetic-chip intonation-chip" `
                + `title="${esc(box.dataset.intonationHint)}">`
                + `🎵 ${esc(box.dataset.intonation)}</span>`);
        }

        box.hidden = false;
        box.querySelector('.word-preview-word').textContent = data.word || '';
        box.querySelector('.word-preview-source').textContent =
            sourceLabel(box, data.source);

        if (!chips.length && !buttons.length) {
            setBody(box, `<p class="word-preview-empty">${esc(box.dataset.empty)}</p>`);
            return;
        }
        setBody(box,
            `<div class="pronunciation" dir="ltr">${chips.join('')}${buttons.join('')}</div>`);
    }

    async function run(box) {
        const input = inputFor(box);
        const language = langSel ? langSel.value : 'en';
        if (!input || !box.dataset.lookupUrl || (language !== 'en' && language !== 'de')) {
            hide(box);
            return;
        }
        const word = input.value.replace(/\s+/g, ' ').trim();
        if (word.length < 2 || word.length > 80 || !LATIN_RE.test(word)) {
            hide(box);
            return;
        }
        if (box.dataset.renderedWord === word
                && box.dataset.renderedLang === language) {
            return;
        }

        const previous = controllers.get(box);
        if (previous) previous.abort();
        const controller = new AbortController();
        controllers.set(box, controller);

        box.hidden = false;
        box.querySelector('.word-preview-word').textContent = word;
        box.querySelector('.word-preview-source').textContent = '';
        setBody(box,
            `<p class="word-preview-empty word-preview-loading">`
            + `${esc(box.dataset.loading)}</p>`);

        const url = `${box.dataset.lookupUrl}?language=${encodeURIComponent(language)}`
            + `&word=${encodeURIComponent(word)}`;
        try {
            const response = await fetch(url, {
                headers: { 'Accept': 'application/json' },
                signal: controller.signal,
            });
            if (!response.ok) throw new Error('http ' + response.status);
            const data = await response.json();
            if (controller.signal.aborted) return;
            box.dataset.renderedWord = word;
            box.dataset.renderedLang = language;
            render(box, data);
        } catch (error) {
            if (error && error.name === 'AbortError') return;
            box.hidden = false;
            box.querySelector('.word-preview-word').textContent = word;
            box.querySelector('.word-preview-source').textContent = '';
            setBody(box,
                `<p class="word-preview-empty">${esc(box.dataset.empty)}</p>`);
        }
    }

    function schedule(box, immediate) {
        clearTimeout(timers.get(box));
        if (immediate) {
            run(box);
            return;
        }
        timers.set(box, setTimeout(() => run(box), 800));
    }

    boxes.forEach((box) => {
        const input = inputFor(box);
        if (!input) return;
        input.addEventListener('input', () => {
            const word = input.value.replace(/\s+/g, ' ').trim();
            if (word !== box.dataset.renderedWord) hide(box);
            schedule(box, false);
        });
        input.addEventListener('blur', () => schedule(box, true));
        if (input.value.trim()) schedule(box, true);
    });
    if (langSel) {
        langSel.addEventListener('change', () => boxes.forEach((box) => schedule(box, true)));
    }
})();
