"""Optional online pronunciation downloader.

The application is offline-first: everything keeps working without an internet
connection.  When the network *is* available, this module tries to fetch
human pronunciation recordings and IPA transcriptions from free dictionary
projects before the local ``espeak-ng`` engine is used:

* English: ``dictionaryapi.dev`` (audio + IPA) with English Wiktionary as a
  fallback for the accent that is missing.
* German: German Wiktionary (IPA + audio hosted on Wikimedia Commons).

Downloaded files are stored under ``MEDIA_ROOT/pronunciation/online`` so they
are served by the application itself and remain available offline afterwards.
The module never raises on network errors: it simply returns empty dictionaries
and the caller falls back to the offline engine or manual upload.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings

from .text_utils import pronunciation_text

MAX_AUDIO_BYTES = 6 * 1024 * 1024
# Wikimedia asks for a descriptive User-Agent with a contact/description URL.
USER_AGENT = ('LeitnerBox/1.0 (offline-first flashcard app; '
              'https://www.mediawiki.org/wiki/API:Etiquette)')
ALLOWED_DOWNLOAD_HOSTS = {
    'api.dictionaryapi.dev',
    'upload.wikimedia.org',
    'commons.wikimedia.org',
}

ONLINE_PREFIX = 'pronunciation/online/'

# A failed request marks the network as unavailable for a short moment, so a
# batch of cards does not wait for the timeout over and over again.
_FAILED_UNTIL = 0.0
_FAILURE_TTL = 20
# HTTP status of the last request; 0 means a network error, 404 means "page or
# word does not exist" (the host is reachable and other spellings may work).
_LAST_STATUS = 0

_JSON_CACHE: dict[str, object] = {}
_JSON_CACHE_MAX = 500


def online_enabled() -> bool:
    return bool(getattr(settings, 'PRONUNCIATION_ONLINE', True))


def _timeout() -> int:
    try:
        return max(1, int(getattr(settings, 'PRONUNCIATION_ONLINE_TIMEOUT', 4)))
    except (TypeError, ValueError):
        return 4


def _base_url() -> str:
    return str(getattr(
        settings, 'PRONUNCIATION_ONLINE_URL',
        'https://api.dictionaryapi.dev/api/v2/entries')).rstrip('/')


def _request(url: str, mark_failure: bool = True) -> bytes | None:
    """Return the response body, or ``None`` on any network/HTTP error.

    ``_LAST_STATUS`` records the HTTP status of the last attempt so callers can
    tell a missing page (404) from an unreachable host (0) or a blocked/limited
    request (403/429).
    """
    global _FAILED_UNTIL, _LAST_STATUS
    _LAST_STATUS = 0
    if mark_failure and time.time() < _FAILED_UNTIL:
        return None  # recently failed: fail fast instead of waiting again
    try:
        request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
        with urllib.request.urlopen(request, timeout=_timeout()) as response:
            _LAST_STATUS = getattr(response, 'status', 200) or 200
            return response.read()
    except urllib.error.HTTPError as exc:
        # The host answered, so the network itself is up.
        _LAST_STATUS = exc.code
        return None
    except (urllib.error.URLError, OSError, ValueError, TimeoutError):
        if mark_failure:
            _FAILED_UNTIL = time.time() + _FAILURE_TTL
        return None


def _get_json(url: str, mark_failure: bool = True):
    if url in _JSON_CACHE:
        return _JSON_CACHE[url]
    data = _request(url, mark_failure=mark_failure)
    if data is None:
        return None
    try:
        value = json.loads(data.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError):
        value = {}
    if len(_JSON_CACHE) < _JSON_CACHE_MAX:
        _JSON_CACHE[url] = value
    return value


def _word(text: str, language: str = '') -> str:
    """Normalise a card side into a dictionary lookup word.

    German articles are removed first (``der Hund`` -> ``Hund``), so the
    dictionary lookup and the downloaded audio only concern the word itself.
    """
    value = pronunciation_text(text, language)
    value = value.strip(' \t\r\n"\'“”‘’()[]{}')
    return value[:80]


def _clean_ipa(value: str) -> str:
    value = ' '.join((value or '').split()).strip()
    if len(value) > 1 and value[0] in '/[' and value[-1] in '/]':
        value = value[1:-1]
    return value.strip()


def _guess_accent(url: str) -> str:
    match = re.search(r'(?:^|[-_/])(us|uk|gb)(?:[-_.]|$)', url or '', re.I)
    if not match:
        return ''
    code = match.group(1).lower()
    return 'uk' if code == 'gb' else code


def _wikitext(host: str, word: str) -> str:
    """Fetch the raw wikitext of a Wiktionary page (with spelling variants)."""
    variants: list[str] = []
    for candidate in (word, word.capitalize(), word.lower(), word.title()):
        if candidate and candidate not in variants:
            variants.append(candidate)
    for candidate in variants:
        url = (
            f'https://{host}/w/api.php?action=parse&prop=wikitext'
            f'&format=json&formatversion=2&redirects=1'
            f'&page={urllib.parse.quote(candidate)}'
        )
        data = _get_json(url)
        if data is None:
            if _LAST_STATUS == 404:
                continue  # this spelling does not exist; try the next one
            break  # network/rate-limit failure: do not hammer more variants
        if isinstance(data, dict):
            text = (data.get('parse') or {}).get('wikitext') or ''
            if text:
                return text
    return ''


def _section(text: str, heading_pattern: str) -> str:
    match = re.search(heading_pattern, text, re.M)
    if not match:
        return ''
    rest = text[match.end():]
    end = re.search(r'^==[^=].*?==\s*$', rest, re.M)
    return rest[:end.start()] if end else rest


def _commons_url(filename: str) -> str:
    """Resolve a Wikimedia Commons file name to a direct download URL."""
    filename = (filename or '').strip()
    if not filename:
        return ''
    title = filename if filename.lower().startswith('file:') else f'File:{filename}'
    url = (
        'https://commons.wikimedia.org/w/api.php?action=query&format=json'
        '&formatversion=2&prop=imageinfo&iiprop=url&titles='
        + urllib.parse.quote(title)
    )
    data = _get_json(url)
    if not isinstance(data, dict):
        return ''
    pages = (data.get('query') or {}).get('pages') or []
    if isinstance(pages, dict):
        pages = list(pages.values())
    for page in pages:
        info = (page.get('imageinfo') or [{}])[0]
        if info.get('url'):
            return info['url']
    return ''


# ---------------------------------------------------------------------------
# English
# ---------------------------------------------------------------------------

_EN_IPA_RE = re.compile(r'\{\{IPA\|en\|([^{}]*)\}\}', re.I)
_EN_AUDIO_RE = re.compile(r'\{\{audio\|en\|([^}|]+)(?:\|([^{}]*))?\}\}', re.I)


def _dictionary_api(word: str, language: str, accents: tuple[str, ...]):
    url = (f'{_base_url()}/{urllib.parse.quote(language)}/'
           f'{urllib.parse.quote(word)}')
    data = _get_json(url)
    if not isinstance(data, list):
        return {}, {}
    phonetic: dict[str, str] = {}
    audio: dict[str, str] = {}
    for entry in data:
        if not isinstance(entry, dict):
            continue
        base = _clean_ipa(entry.get('phonetic') or '')
        for item in entry.get('phonetics') or []:
            if not isinstance(item, dict):
                continue
            text = _clean_ipa(item.get('text') or '')
            audio_url = item.get('audio') or ''
            accent = _guess_accent(audio_url)
            if not accent:
                if audio_url:
                    for candidate in accents:
                        if candidate not in audio:
                            accent = candidate
                            break
                elif text:
                    for candidate in accents:
                        if candidate not in phonetic:
                            accent = candidate
                            break
            if accent not in accents:
                continue
            if text and accent not in phonetic:
                phonetic[accent] = text
            if audio_url and accent not in audio:
                audio[accent] = audio_url
        if base:
            for candidate in accents:
                phonetic.setdefault(candidate, base)
    return phonetic, audio


def _english_phonetics(section: str) -> dict[str, str]:
    phonetic: dict[str, str] = {}
    for match in _EN_IPA_RE.finditer(section):
        tokens = [token.strip() for token in match.group(1).split('|')]
        ipa = ''
        for token in tokens:
            if len(token) > 2 and token[0] in '/[' and token[-1] in '/]':
                ipa = _clean_ipa(token)
                break
        if not ipa:
            continue
        marker = ' '.join(tokens).lower()
        accent = ''
        if re.search(r'\ba=ga\b|general american', marker):
            accent = 'us'
        elif re.search(r'\ba=rp\b|received pronunciation', marker):
            accent = 'uk'
        if accent:
            phonetic.setdefault(accent, ipa)
        else:
            for candidate in ('us', 'uk'):
                if candidate not in phonetic:
                    phonetic[candidate] = ipa
                    break
    return phonetic


def _english_audio_files(section: str) -> dict[str, str]:
    files: dict[str, str] = {}
    for match in _EN_AUDIO_RE.finditer(section):
        filename = match.group(1).strip()
        marker = f'{match.group(2) or ""} {filename}'.lower()
        accent = ''
        if re.search(r'\b(?:us|ga)\b', marker) or 'en-us' in marker or '-us-' in marker:
            accent = 'us'
        elif re.search(r'\b(?:uk|rp)\b', marker) or 'en-uk' in marker or '-uk-' in marker:
            accent = 'uk'
        if accent and accent not in files:
            files[accent] = filename
    return files


def _fetch_english(word: str):
    # dictionaryapi.dev has reliable IPA text, but its media URLs are often
    # blocked (HTTP 403), so audio always comes from Wikimedia Commons via
    # Wiktionary.  The dictionary IPA is used first because it is cleaner.
    phonetic, _unused_audio = _dictionary_api(word, 'en', ('us', 'uk'))
    audio_urls: dict[str, str] = {}

    section = _section(_wikitext('en.wiktionary.org', word),
                       r'^==\s*English\s*==\s*$')
    if section:
        for accent, value in _english_phonetics(section).items():
            phonetic.setdefault(accent, value)
        for accent, filename in _english_audio_files(section).items():
            url = _commons_url(filename)
            if url:
                audio_urls[accent] = url
    return phonetic, audio_urls


# ---------------------------------------------------------------------------
# German
# ---------------------------------------------------------------------------

_DE_IPA_RE = re.compile(r'\{\{Lautschrift\|([^}|]+)', re.I)
_DE_AUDIO_RE = re.compile(r'\{\{Audio\|([^}|]+\.(?:ogg|oga|mp3|wav))', re.I)


def _german_section(text: str) -> str:
    section = _section(
        text,
        r'^==[^\n]*\{\{\s*Sprache\s*\|\s*Deutsch\s*\}\}[^\n]*==\s*$')
    return section or text


def _fetch_german(word: str):
    section = _german_section(_wikitext('de.wiktionary.org', word))
    phonetic: dict[str, str] = {}
    audio_urls: dict[str, str] = {}
    if not section:
        return phonetic, audio_urls

    ipa_match = _DE_IPA_RE.search(section)
    if ipa_match:
        value = _clean_ipa(ipa_match.group(1))
        if value:
            phonetic['de'] = value

    candidates = [match.group(1).strip()
                  for match in _DE_AUDIO_RE.finditer(section)]
    # Prefer the headword recording (De-<word>.ogg) over dialect examples.
    preferred = [name for name in candidates if name.lower().startswith('de-')]
    for filename in preferred + candidates:
        url = _commons_url(filename)
        if url:
            audio_urls['de'] = url
            break
    return phonetic, audio_urls


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def _download_audio(url: str, word: str, language: str, accent: str) -> str:
    if not url:
        return ''
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ('http', 'https'):
        return ''
    if parsed.hostname not in ALLOWED_DOWNLOAD_HOSTS:
        return ''

    extension = os.path.splitext(parsed.path)[1].lower()
    if extension not in ('.mp3', '.ogg', '.oga', '.wav', '.m4a', '.webm',
                         '.aac', '.flac'):
        extension = '.mp3'

    digest = hashlib.sha1(
        f'online|{language}|{accent}|{word}'.encode('utf-8')).hexdigest()[:20]
    filename = f'{digest}{extension}'
    directory = os.path.join(settings.MEDIA_ROOT, 'pronunciation', 'online')
    os.makedirs(directory, exist_ok=True)
    full_path = os.path.join(directory, filename)

    if os.path.isfile(full_path) and os.path.getsize(full_path) > 0:
        return ONLINE_PREFIX + filename

    data = _request(url, mark_failure=False)
    if not data or len(data) > MAX_AUDIO_BYTES:
        return ''
    # Reject HTML error pages that some services return with HTTP 200.
    if data[:5].lower() == b'<!doc' or data[:5].lower() == b'<html':
        return ''
    try:
        with open(full_path, 'wb') as handle:
            handle.write(data)
    except OSError:
        return ''
    return ONLINE_PREFIX + filename


def fetch_online(text: str, language: str) -> tuple[dict[str, str], dict[str, str]]:
    """Fetch human pronunciation for one card side.

    Returns ``(phonetic, audio)`` dictionaries keyed by accent (``us``, ``uk``
    for English and ``de`` for German).  Either dictionary can be empty.
    """
    global _FAILED_UNTIL
    if not online_enabled():
        return {}, {}
    word = _word(text, language)
    if not word:
        return {}, {}
    if time.time() < _FAILED_UNTIL:
        return {}, {}

    if language == 'en':
        phonetic, audio_urls = _fetch_english(word)
    elif language == 'de':
        phonetic, audio_urls = _fetch_german(word)
    else:
        return {}, {}

    if not phonetic and not audio_urls:
        return {}, {}

    # At least one request succeeded: allow the next card to try again even if
    # an individual audio download failed.
    _FAILED_UNTIL = 0.0
    audio: dict[str, str] = {}
    for accent, url in audio_urls.items():
        path = _download_audio(url, word, language, accent)
        if path:
            audio[accent] = path
    return phonetic, audio


def online_available() -> bool:
    """Best-effort connectivity check used to produce a helpful message."""
    if not online_enabled():
        return False
    if time.time() < _FAILED_UNTIL:
        return False
    _request(f'{_base_url()}/en/hello', mark_failure=True)
    # Any HTTP status means the host answered; only a network error gives 0.
    return _LAST_STATUS != 0
