/* PWA support: service-worker registration + install button. */
(function () {
    'use strict';

    var swUrl = window.LEITNER_SW_URL || '/sw.js';
    if ('serviceWorker' in navigator) {
        window.addEventListener('load', function () {
            navigator.serviceWorker.register(swUrl, { scope: '/' })
                .catch(function () { /* keep working as a normal web app */ });
        });
    }

    var button = document.getElementById('pwaInstallBtn');
    var deferredPrompt = null;
    var standalone = false;
    try {
        standalone = window.matchMedia('(display-mode: standalone)').matches ||
            window.navigator.standalone === true;
    } catch (e) { standalone = false; }

    function setButton(visible) {
        if (!button) return;
        button.hidden = !visible || standalone;
    }

    function message(key, fallback) {
        return (window.I18N && window.I18N[key]) || fallback;
    }

    window.addEventListener('beforeinstallprompt', function (event) {
        event.preventDefault();
        deferredPrompt = event;
        setButton(true);
    });

    window.addEventListener('appinstalled', function () {
        deferredPrompt = null;
        setButton(false);
        window.alert(message('appInstalled', 'The app was installed on this device.'));
    });

    if (button) {
        // iOS Safari has no beforeinstallprompt event; show the button so the
        // user can learn the Share -> Add to Home Screen path.
        var ua = navigator.userAgent || '';
        var isIos = /iphone|ipad|ipod/i.test(ua);
        var isSafari = /safari/i.test(ua) && !/chrome|crios|fxios|edgios/i.test(ua);
        if (isIos && isSafari && !standalone) setButton(true);

        button.addEventListener('click', function () {
            if (deferredPrompt) {
                var promptEvent = deferredPrompt;
                deferredPrompt = null;
                promptEvent.prompt();
                if (promptEvent.userChoice && promptEvent.userChoice.then) {
                    promptEvent.userChoice.then(function () { setButton(false); });
                } else {
                    setButton(false);
                }
                return;
            }
            window.alert(message(
                'pwaIosHint',
                'In Safari, tap Share and choose “Add to Home Screen”.'));
        });
    }
})();
