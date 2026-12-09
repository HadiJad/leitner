(() => {
    const LIMIT = 30 * 60 * 1000;
    let timer = null;

    const getCsrf = () => {
        const match = document.cookie.match(/csrftoken=([^;]+)/);
        if (match) return match[1];
        const field = document.querySelector('[name=csrfmiddlewaretoken]');
        return field ? field.value : '';
    };

    function signOut() {
        const form = document.createElement('form');
        form.method = 'POST';
        form.action = '/logout/';
        form.style.display = 'none';
        [['csrfmiddlewaretoken', getCsrf()], ['timeout', '1']].forEach(([name, value]) => {
            const input = document.createElement('input');
            input.type = 'hidden';
            input.name = name;
            input.value = value;
            form.appendChild(input);
        });
        document.body.appendChild(form);
        form.submit();
    }

    function resetTimer() {
        if (timer) clearTimeout(timer);
        timer = setTimeout(signOut, LIMIT);
    }

    ['click', 'keydown', 'mousemove'].forEach((event) => {
        document.addEventListener(event, resetTimer, { passive: true });
    });
    resetTimer();
})();
