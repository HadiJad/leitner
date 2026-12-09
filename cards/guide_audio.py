"""Pronunciation audio for the words used as examples on the guide page.

The guide at ``/pronunciation/`` lists many example words.  Every example is
followed by small play buttons (US/UK for English, DE for German).  This module
turns one example word + accent into a locally cached audio file:

1. if a file was already downloaded or generated, reuse it (works offline);
2. otherwise, when online pronunciation is enabled, download the human
   recording from the same free dictionary projects used for cards;
3. finally fall back to the local ``espeak-ng`` WAV.

The downloaded/generated files live under ``MEDIA_ROOT`` like every other
pronunciation file, so playback needs no internet afterwards.
"""
from __future__ import annotations

import hashlib
import os

from django.conf import settings

from .models import ACCENT_ORDER
from .online_pronunciation import ONLINE_PREFIX, online_enabled
from .pronunciation import _audio_filename, synthesize
from .text_utils import pronunciation_text

# Words shown in the example column of the guide tables.  The management
# command pre-fills these so the first click is instant; the live view also
# handles any other word passed by the template tag.
GUIDE_EXAMPLES = {
    'en': (
        # vowels
        'see', 'sit', 'bed', 'cat', 'father', 'hot', 'law', 'book', 'food',
        'cup', 'about', 'bird', 'day', 'my', 'boy', 'now', 'go', 'near',
        'hair', 'tour',
        # consonants
        'think', 'this', 'ship', 'measure', 'chair', 'job', 'sing', 'we',
        'very', 'red', 'light',
        # American vs British / stress examples
        'car', 'teacher', 'ask', 'dance', 'box', 'water', 'better', 'begin',
        'information', 'record',
    ),
    'de': (
        'Mädchen', 'schön', 'über', 'Buch', 'ich', 'Schule', 'Sprache',
        'Stadt', 'Zeit', 'Wasser', 'Vater', 'Vase', 'Straße', 'ein', 'Liebe',
        'neu', 'Häuser', 'rot', 'singen',
    ),
}

# Filled after an audio file has been resolved.  A process-local cache keeps
# repeated guide clicks instant without touching the disk or the network.
_AUDIO_CACHE: dict[tuple[str, str, str], str] = {}

_AUDIO_EXTENSIONS = ('.mp3', '.ogg', '.oga', '.wav', '.m4a', '.webm',
                     '.aac', '.flac')


def _online_filename(word: str, language: str, accent: str) -> str:
    """Same deterministic name used by ``online_pronunciation``."""
    digest = hashlib.sha1(
        f'online|{language}|{accent}|{word}'.encode('utf-8')).hexdigest()[:20]
    return digest


def _existing_audio(word: str, language: str, accent: str) -> str:
    """Return an already cached local path for this word, or ''."""
    media_root = settings.MEDIA_ROOT

    generated_name = _audio_filename(word, language, accent)
    generated_path = os.path.join(
        media_root, 'pronunciation', 'generated', generated_name)
    if os.path.isfile(generated_path) and os.path.getsize(generated_path) > 0:
        return f'pronunciation/generated/{generated_name}'

    digest = _online_filename(word, language, accent)
    online_dir = os.path.join(media_root, 'pronunciation', 'online')
    for extension in _AUDIO_EXTENSIONS:
        full_path = os.path.join(online_dir, f'{digest}{extension}')
        if os.path.isfile(full_path) and os.path.getsize(full_path) > 0:
            return ONLINE_PREFIX + f'{digest}{extension}'
    return ''


def ensure_guide_audio(word: str, language: str, accent: str,
                       online: bool | None = None) -> str:
    """Return a MEDIA_ROOT-relative audio path for one guide example word.

    ``online=None`` follows the application setting; ``online=False`` forces
    the offline engine (but an already downloaded human file is still reused).
    Returns ``''`` when no audio can be produced (for example when ``espeak-ng``
    is missing and the network is unavailable).
    """
    if accent not in ACCENT_ORDER.get(language, ()):
        return ''
    word = pronunciation_text(word, language)
    if not word:
        return ''

    key = (language, accent, word)
    cached = _AUDIO_CACHE.get(key)
    if cached and os.path.isfile(os.path.join(settings.MEDIA_ROOT, cached)):
        return cached

    existing = _existing_audio(word, language, accent)
    if existing:
        _AUDIO_CACHE[key] = existing
        return existing

    if online is None:
        online = online_enabled()

    if online:
        try:
            from .online_pronunciation import fetch_online
            _phonetic, audio = fetch_online(word, language)
            path = audio.get(accent) or ''
            if path:
                _AUDIO_CACHE[key] = path
                return path
        except Exception:
            # A network problem must never break the guide page.
            pass

    generated = synthesize(word, language, accent)
    if generated:
        _AUDIO_CACHE[key] = generated
    return generated
