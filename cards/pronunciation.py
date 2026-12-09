"""Pronunciation for English and German cards.

The application is offline-first.  For every card side written in English or
German it tries, in this order:

1. a human recording + IPA from the internet (see ``online_pronunciation``),
2. a locally generated IPA + WAV with ``espeak-ng``,
3. an IPA-only result when audio synthesis is not possible.

If nothing can be generated, the card is still created normally and the user
can upload a separate US / UK / DE audio file from the "All Cards" page.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess

from django.conf import settings

from .text_utils import pronunciation_text

ESPEAK = shutil.which('espeak-ng') or shutil.which('espeak')

VOICES = {
    'en': {'us': 'en-us', 'uk': 'en-gb'},
    'de': {'de': 'de'},
}

ACCENT_ORDER = {'en': ('us', 'uk'), 'de': ('de',)}

ONLINE_PREFIX = 'pronunciation/online/'

_LATIN_RE = re.compile(r'[A-Za-z\u00c0-\u024f]')


def espeak_available() -> bool:
    return bool(ESPEAK)


def online_enabled() -> bool:
    return bool(getattr(settings, 'PRONUNCIATION_ONLINE', True))


def looks_like_target_language(text: str, language: str) -> bool:
    """True when a card side should get a phonetic/audio pronunciation.

    English and German are written with Latin letters. Persian (or a Persian
    translation on the other side) is therefore left untouched automatically.
    """
    return language in VOICES and bool(_LATIN_RE.search(text or ''))


def _run(args: list[str], timeout: int = 20) -> subprocess.CompletedProcess:
    return subprocess.run(
        args,
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
        timeout=timeout,
    )


def _text_args(text: str) -> list[str]:
    # ``--`` prevents a word starting with "-" from being parsed as an option.
    return ['--', text]


def get_ipa(text: str, language: str, accent: str) -> str:
    """Return an IPA transcription, or '' if espeak-ng is unavailable.

    German leading articles are ignored, so ``der Hund`` gets the same
    transcription as ``Hund``.
    """
    text = pronunciation_text(text, language)
    if not ESPEAK or not text:
        return ''
    voice = VOICES.get(language, {}).get(accent)
    if not voice:
        return ''
    try:
        result = _run([ESPEAK, '-q', '--ipa', '-v', voice, *_text_args(text)])
    except (OSError, subprocess.SubprocessError):
        return ''
    if result.returncode != 0:
        return ''
    return ' '.join(result.stdout.split()).strip()


def _audio_filename(text: str, language: str, accent: str) -> str:
    digest = hashlib.sha1(
        f'{language}|{accent}|{text}'.encode('utf-8')).hexdigest()[:20]
    return f'{digest}.wav'


def synthesize(text: str, language: str, accent: str) -> str:
    """Create a WAV file locally and return its MEDIA_ROOT-relative path.

    German leading articles are skipped for the audio as well.
    """
    text = pronunciation_text(text, language)
    if not ESPEAK or not text:
        return ''
    voice = VOICES.get(language, {}).get(accent)
    if not voice:
        return ''
    directory = os.path.join(settings.MEDIA_ROOT, 'pronunciation', 'generated')
    os.makedirs(directory, exist_ok=True)
    filename = _audio_filename(text, language, accent)
    full_path = os.path.join(directory, filename)
    if not (os.path.isfile(full_path) and os.path.getsize(full_path) > 0):
        try:
            result = _run([ESPEAK, '-w', full_path, '-v', voice,
                           *_text_args(text)])
        except (OSError, subprocess.SubprocessError):
            return ''
        if result.returncode != 0:
            return ''
    if not (os.path.isfile(full_path) and os.path.getsize(full_path) > 0):
        return ''
    return f'pronunciation/generated/{filename}'


def _online_complete(audio: dict, accents: tuple[str, ...]) -> bool:
    return all(str(audio.get(accent) or '').startswith(ONLINE_PREFIX)
               for accent in accents)


def _fetch_online(text: str, language: str):
    """Import lazily so this module keeps working if the online file is absent."""
    from .online_pronunciation import fetch_online
    return fetch_online(text, language)


def needs_online_download(card) -> bool:
    """True when at least one target side still lacks an internet recording."""
    for side in ('front', 'back'):
        text = getattr(card, side) or ''
        if not looks_like_target_language(text, card.language):
            continue
        phonetic = getattr(card, f'{side}_phonetic') or {}
        audio = getattr(card, f'{side}_audio') or {}
        for accent in ACCENT_ORDER.get(card.language, ()):
            if not str(audio.get(accent) or '').startswith(ONLINE_PREFIX):
                return True
            if not phonetic.get(accent):
                return True
    return False


def apply_pronunciation(card, force: bool = False, online: bool | None = None) -> bool:
    """Fill a card's phonetic/audio JSON fields for its target-language side(s).

    Online human recordings are attempted first (unless ``online=False``), then
    the offline ``espeak-ng`` engine fills whatever is still missing.  Phonetics
    are always generated when possible, even if audio synthesis fails.

    Returns True when something was generated (or an existing value was
    intentionally cleared because the side is no longer English/German).
    """
    if online is None:
        online = online_enabled()
    changed = False
    for side in ('front', 'back'):
        text = getattr(card, side) or ''
        if not looks_like_target_language(text, card.language):
            if getattr(card, f'{side}_phonetic') or getattr(card, f'{side}_audio'):
                setattr(card, f'{side}_phonetic', {})
                setattr(card, f'{side}_audio', {})
                changed = True
            continue

        accents = ACCENT_ORDER.get(card.language, ())
        old_phonetic = getattr(card, f'{side}_phonetic') or {}
        old_audio = getattr(card, f'{side}_audio') or {}
        phonetic = {accent: old_phonetic[accent]
                    for accent in accents if old_phonetic.get(accent)}
        audio = {accent: old_audio[accent]
                 for accent in accents if old_audio.get(accent)}

        # 1) Try the internet first (human recordings + dictionary IPA).
        used_online = False
        missing_phonetic = any(not phonetic.get(accent) for accent in accents)
        if online and (force or missing_phonetic
                       or not _online_complete(audio, accents)):
            online_phonetic, online_audio = _fetch_online(text, card.language)
            if online_phonetic or online_audio:
                used_online = True
            for accent in accents:
                if online_phonetic.get(accent):
                    phonetic[accent] = online_phonetic[accent]
                if online_audio.get(accent):
                    audio[accent] = online_audio[accent]

        # 2) Fill the rest with the local espeak-ng engine.  Online results are
        # never overwritten; ``force`` only regenerates the offline values when
        # the internet was not used for this side.
        regenerate_offline = force and not used_online
        for accent in accents:
            if regenerate_offline or not phonetic.get(accent):
                value = get_ipa(text, card.language, accent)
                if value:
                    phonetic[accent] = value
            if regenerate_offline or not audio.get(accent):
                path = synthesize(text, card.language, accent)
                if path:
                    audio[accent] = path

        if phonetic != old_phonetic or audio != old_audio:
            setattr(card, f'{side}_phonetic', phonetic)
            setattr(card, f'{side}_audio', audio)
            changed = True

    if changed:
        card.save(update_fields=[
            'front_phonetic', 'back_phonetic', 'front_audio', 'back_audio',
        ])
    return changed


def fetch_online_for_card(card) -> bool:
    """Download missing internet phonetics/audio for one card.

    Unlike :func:`apply_pronunciation`, this never calls ``espeak-ng``: it is
    used by the "download missing pronunciations" button, so the user can retry
    the internet source later without touching the offline fallback.
    """
    changed = False
    for side in ('front', 'back'):
        text = getattr(card, side) or ''
        if not looks_like_target_language(text, card.language):
            continue
        accents = ACCENT_ORDER.get(card.language, ())
        old_phonetic = getattr(card, f'{side}_phonetic') or {}
        old_audio = getattr(card, f'{side}_audio') or {}
        phonetic = dict(old_phonetic)
        audio = dict(old_audio)

        online_phonetic, online_audio = _fetch_online(text, card.language)
        for accent in accents:
            if online_phonetic.get(accent):
                phonetic[accent] = online_phonetic[accent]
            if online_audio.get(accent):
                audio[accent] = online_audio[accent]

        if phonetic != old_phonetic or audio != old_audio:
            setattr(card, f'{side}_phonetic', phonetic)
            setattr(card, f'{side}_audio', audio)
            changed = True

    if changed:
        card.save(update_fields=[
            'front_phonetic', 'back_phonetic', 'front_audio', 'back_audio',
        ])
    return changed
