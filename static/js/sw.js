/* Leitner Box service worker: offline shell + static/audio runtime caches. */
const CACHE_VERSION = 'leitner-v1';
const STATIC_CACHE = CACHE_VERSION + '-static';
const MEDIA_CACHE = CACHE_VERSION + '-media';
const OFFLINE_URL = '/static/offline.html';
const MAX_MEDIA_ENTRIES = 200;

const PRECACHE = [
    '/static/css/main.css',
    '/static/js/theme.js',
    '/static/js/pronunciation.js',
    '/static/js/idle.js',
    '/static/js/study.js',
    '/static/js/tabletools.js',
    '/static/js/word-preview.js',
    '/static/js/pwa.js',
    '/static/icons/icon-192.png',
    '/static/icons/icon-512.png',
    '/static/icons/apple-touch-icon.png',
    OFFLINE_URL
];

self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(STATIC_CACHE)
            .then((cache) => Promise.all(
                PRECACHE.map((url) => cache.add(url).catch(() => null))
            ))
            .then(() => self.skipWaiting())
    );
});

self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys()
            .then((keys) => Promise.all(
                keys.filter((key) => !key.startsWith(CACHE_VERSION))
                    .map((key) => caches.delete(key))
            ))
            .then(() => self.clients.claim())
    );
});

function trimCache(cacheName, maxEntries) {
    return caches.open(cacheName).then((cache) =>
        cache.keys().then((keys) => {
            if (keys.length <= maxEntries) return null;
            return Promise.all(
                keys.slice(0, keys.length - maxEntries)
                    .map((key) => cache.delete(key))
            );
        })
    );
}

function networkFirst(request, fallbackUrl) {
    return fetch(request).catch(() =>
        caches.match(request).then((cached) =>
            cached || (fallbackUrl ? caches.match(fallbackUrl) : undefined)
        )
    );
}

self.addEventListener('fetch', (event) => {
    const request = event.request;
    if (request.method !== 'GET') return;

    let url;
    try {
        url = new URL(request.url);
    } catch (e) {
        return;
    }
    if (url.origin !== self.location.origin) return;

    // Never cache authenticated HTML pages: a shared device must not expose
    // another user's cards from the HTTP cache. Use the static offline page.
    if (request.mode === 'navigate') {
        event.respondWith(networkFirst(request, OFFLINE_URL).then((response) => {
            if (response) return response;
            return caches.match(OFFLINE_URL);
        }));
        return;
    }

    // Static assets: serve from cache immediately and refresh in background.
    if (url.pathname.startsWith('/static/')) {
        event.respondWith(
            caches.open(STATIC_CACHE).then((cache) =>
                cache.match(request).then((cached) => {
                    const network = fetch(request).then((response) => {
                        if (response && response.ok) {
                            cache.put(request, response.clone());
                        }
                        return response;
                    }).catch(() => cached);
                    return cached || network;
                })
            )
        );
        return;
    }

    // Pronunciation audio: cache on first play so it keeps working offline.
    if (url.pathname.startsWith('/media/pronunciation/')) {
        event.respondWith(
            caches.open(MEDIA_CACHE).then((cache) =>
                cache.match(request).then((cached) => {
                    if (cached) return cached;
                    return fetch(request).then((response) => {
                        if (response && response.ok) {
                            cache.put(request, response.clone());
                            trimCache(MEDIA_CACHE, MAX_MEDIA_ENTRIES);
                        }
                        return response;
                    });
                })
            )
        );
        return;
    }

    // Manifest and other same-origin GET requests: network first, cache fallback.
    event.respondWith(networkFirst(request));
});
