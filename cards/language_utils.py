"""Helpers for the project's two UI languages (Persian / English).

The app stores the active language in two cookies:

* Django's own ``django_language`` cookie, used by ``LocaleMiddleware``;
* the legacy ``lang`` cookie used by older versions and the JavaScript code.

``lang_manual`` marks an explicit choice made with the language switcher.  When
it exists, automatic IP-based detection is skipped so the user's choice wins.
"""

from django.conf import settings

LANGUAGE_COOKIE_AGE = 365 * 24 * 3600
LANGUAGE_COOKIES = ('lang',)


def set_language_cookies(response, lang, manual=False):
    """Persist ``lang`` in both cookie names used by the application."""
    response.set_cookie(
        'lang', lang, max_age=LANGUAGE_COOKIE_AGE, samesite='Lax')
    response.set_cookie(
        settings.LANGUAGE_COOKIE_NAME, lang,
        max_age=LANGUAGE_COOKIE_AGE, samesite='Lax')
    if manual:
        response.set_cookie(
            'lang_manual', '1', max_age=LANGUAGE_COOKIE_AGE, samesite='Lax')
    return response


def clear_language_override(response):
    """Remove the manual marker so the next request is detected from the IP."""
    response.delete_cookie('lang_manual')
    response.delete_cookie('lang')
    response.delete_cookie(settings.LANGUAGE_COOKIE_NAME)
    return response
