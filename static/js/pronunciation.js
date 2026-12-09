/* Play locally stored pronunciation files. No internet connection needed. */
(() => {
    let currentAudio = null;

    document.addEventListener('click', (event) => {
        const button = event.target.closest('[data-audio]');
        if (!button) return;
        event.preventDefault();
        event.stopPropagation();

        const url = button.getAttribute('data-audio');
        if (!url) return;

        if (currentAudio) {
            currentAudio.pause();
            currentAudio = null;
        }
        currentAudio = new Audio(url);
        button.classList.add('playing');
        const clear = () => button.classList.remove('playing');
        currentAudio.addEventListener('ended', clear, { once: true });
        currentAudio.addEventListener('error', clear, { once: true });
        currentAudio.play().catch(clear);
    });
})();
