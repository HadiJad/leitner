"""Look up phonetics + US/UK (or German) audio for a single entered word.

This powers the live preview on the *New card* form: as soon as the user types
an English or German word, the page asks the server for its pronunciation.  The
server uses the exact same pipeline as saving a card:

1. reuse an already downloaded/generated file,
2. download the human recording and dictionary IPA (when online is enabled),
3. fall back to the local ``espeak-ng`` engine.

Nothing is stored in the database here; the preview only shows what a card
would receive.  Saving the card runs :func:`cards.pronunciation.apply_pronunciation`,
which reuses the files this lookup already downloaded, so the user never
downloads the same word twice.
"""
from __future__ import annotations

from .guide_audio import ensure_guide_audio
from .pronunciation import (
    ACCENT_ORDER, get_ipa, looks_like_target_language, online_enabled,
)
from .text_utils import pronunciation_text


def lookup_word_pronunciation(text: str, language: str = 'en',
                              online: bool | None = None) -> dict:
    """Return phonetics and audio paths for one word.

    The result is a plain dictionary::

        {
            'word': 'hello',
            'language': 'en',
            'phonetic': {'us': 'həˈloʊ', 'uk': 'həˈləʊ'},
            'audio': {'us': 'pronunciation/online/....ogg', ...},
            'intonation': True,
            'used_online': True,
        }

    ``audio`` values are ``MEDIA_ROOT``-relative paths; the caller turns them
    into URLs.  The function never raises: a network or engine failure simply
    leaves that part empty.
    """
    word = pronunciation_text(text, language)
    result = {
        'word': word,
        'language': language,
        'phonetic': {},
        'audio': {},
        'intonation': False,
        'used_online': False,
    }
    if (not word or language not in ('en', 'de')
            or not looks_like_target_language(word, language)):
        return result

    accents = ACCENT_ORDER.get(language, ())
    if not accents:
        return result
    if online is None:
        online = online_enabled()

    # 1) Human recordings + dictionary IPA from the internet.
    if online:
        try:
            from .online_pronunciation import fetch_online
            online_phonetic, online_audio = fetch_online(word, language)
        except Exception:
            online_phonetic, online_audio = {}, {}
        for accent in accents:
            if online_phonetic.get(accent):
                result['phonetic'][accent] = online_phonetic[accent]
            if online_audio.get(accent):
                result['audio'][accent] = online_audio[accent]
        result['used_online'] = bool(result['phonetic'] or result['audio'])

    # 2) Offline engine fills every accent the internet could not provide.
    for accent in accents:
        if not result['phonetic'].get(accent):
            value = get_ipa(word, language, accent)
            if value:
                result['phonetic'][accent] = value
        if not result['audio'].get(accent):
            path = ensure_guide_audio(word, language, accent, online=False)
            if path:
                result['audio'][accent] = path

    result['intonation'] = bool(result['phonetic'])
    return result
