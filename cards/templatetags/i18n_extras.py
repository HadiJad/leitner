from django import template
from django.urls import reverse
from django.utils import timezone as djtz
from django.utils.html import escape
from django.utils.safestring import mark_safe
import re
import jdatetime
register = template.Library()

_LATIN_RE = re.compile(r'[A-Za-z\u00c0-\u024f]')


def _guide_buttons(word, language, compact):
    language = language if language in ('en', 'de') else 'en'
    accents = ('us', 'uk') if language == 'en' else ('de',)
    labels = {'us': 'US', 'uk': 'UK', 'de': 'DE'}
    buttons = []
    for accent in accents:
        url = reverse('cards:pronunciation_word_audio', kwargs={
            'language': language, 'accent': accent, 'word': word})
        label = labels[accent]
        if compact:
            buttons.append(
                f'<button type="button" class="pronounce-btn is-compact" '
                f'data-audio="{escape(url)}" title="{label}" '
                f'aria-label="{label}">🔊</button>')
        else:
            buttons.append(
                f'<button type="button" class="pronounce-btn" '
                f'data-audio="{escape(url)}" title="{label}" '
                f'aria-label="{label}">🔊 <span>{label}</span></button>')
    return ''.join(buttons)


@register.filter
def guide_audio(text, language='en'):
    """Render example word(s) of the pronunciation guide with play buttons.

    ``text`` may contain several comma/slash separated examples (``Buch, ich``);
    each word gets its own button.  English shows US and UK, German shows DE.
    The audio URL points at a local view that downloads the human recording on
    first use (when online) and otherwise generates an offline WAV.
    """
    language = language if language in ('en', 'de') else 'en'
    parts = []
    for word in re.split(r'[,;/]', text or ''):
        word = word.strip()
        if not word or not _LATIN_RE.search(word):
            continue
        parts.append(
            f'<span class="guide-word"><span class="guide-word-text">'
            f'{escape(word)}</span>{_guide_buttons(word, language, False)}'
            f'</span>')
    return mark_safe(' '.join(parts))


@register.filter
def guide_audio_compact(text, language='en'):
    """Like :func:`guide_audio`, but for a single word inside a sentence.

    Only a small speaker icon is added, so the example stays readable in the
    middle of a paragraph.  ``text`` may be ``display|spoken`` to show one
    spelling but pronounce another (stress examples such as ``REcord`` vs
    ``reCORD`` both use the word *record*).
    """
    display, _sep, spoken = (text or '').partition('|')
    word = ' '.join(display.split()).strip()
    spoken = ' '.join((spoken or word).split()).strip()
    if not word or not spoken or not _LATIN_RE.search(spoken):
        return mark_safe(escape(word))
    return mark_safe(
        f'<span class="guide-word guide-word-inline">'
        f'<span class="guide-word-text">{escape(word)}</span>'
        f'{_guide_buttons(spoken, language, True)}</span>')



@register.filter
def ipa_stress(value):
    """Escape an IPA string and highlight its stress marks.

    ``ˈ`` marks the primary stress and ``ˌ`` the secondary stress.  They are
    wrapped in spans so the card can colour them without changing the text.
    The value always comes from espeak-ng, but it is escaped first anyway.
    """
    if not value:
        return ''
    text = escape(str(value))
    text = text.replace('ˈ', '<span class="ipa-stress">ˈ</span>')
    text = text.replace('ˌ', '<span class="ipa-secondary">ˌ</span>')
    return mark_safe(text)


@register.filter
def dict_get(mapping, key):
    """Safe dictionary lookup for templates: ``uploads|dict_get:accent``."""
    try:
        return mapping.get(key)
    except AttributeError:
        return None


@register.filter
def fmt_dt(value, lang='fa'):
    if not value:
        return '—'
    try:
        if djtz.is_aware(value):
            value = djtz.localtime(value).replace(tzinfo=None)
        if lang == 'fa':
            return jdatetime.datetime.fromgregorian(datetime=value).strftime('%Y/%m/%d %H:%M')
        return value.strftime('%Y-%m-%d %H:%M')
    except Exception:
        return str(value)
