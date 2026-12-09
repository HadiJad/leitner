"""Small helpers shared by the pronunciation modules.

German vocabulary cards are often written together with their definite or
indefinite article (``der Hund``, ``die Katze``, ``ein Haus``).  The article
belongs to the card text, but the pronunciation downloader/synthesizer should
only speak the actual word.  :func:`pronunciation_text` removes a leading
article while leaving the stored card text untouched.
"""
from __future__ import annotations

import re

# Definite, indefinite and negative articles in their common inflected forms.
GERMAN_ARTICLES = {
    'der', 'die', 'das', 'den', 'dem', 'des',
    'ein', 'eine', 'einen', 'einem', 'einer', 'eines',
    'kein', 'keine', 'keinen', 'keinem', 'keiner', 'keines',
}

# Only a *leading* article followed by more text is removed.  A card that is
# just the word "die" (or a phrase such as "die Frau im Haus") therefore keeps
# its meaning; only the first article is ignored for the audio.
_GERMAN_ARTICLE_RE = re.compile(
    r'^\s*(?:' + '|'.join(sorted(GERMAN_ARTICLES, key=len, reverse=True))
    + r')\s+(?=\S)',
    re.I,
)


def pronunciation_text(text: str, language: str = '') -> str:
    """Return the text that should be spoken/transcribed for a card side.

    German leading articles are dropped (``der Hund`` -> ``Hund``).  Other
    languages and ordinary card text are returned unchanged apart from
    collapsed whitespace.
    """
    value = ' '.join((text or '').split()).strip()
    if language == 'de' and value:
        value = _GERMAN_ARTICLE_RE.sub('', value, count=1).strip()
    return value
