from django.conf import settings

from . import geo
from .language_utils import set_language_cookies


class LanguageCookieMiddleware:
    """Keep the project's legacy `lang` cookie in sync with Django i18n."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        legacy = request.COOKIES.get('lang')
        if legacy in ('fa', 'en') and not request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME):
            request.COOKIES[settings.LANGUAGE_COOKIE_NAME] = legacy
        return self.get_response(request)


class IPLanguageMiddleware:
    """Choose Persian for Iranian IPs and English for every other country.

    * The country is resolved by :mod:`cards.geo` (CDN header first, then a
      cached free lookup).
    * A manual choice made with the language switcher stores ``lang_manual``;
      while it exists this middleware leaves the user's choice alone.
    * If the country cannot be determined (localhost, LAN, no internet) the
      normal Django language negotiation is kept.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        self._apply(request)
        response = self.get_response(request)
        lang = getattr(request, '_ip_language', None)
        if lang:
            set_language_cookies(response, lang)
        return response

    @staticmethod
    def _apply(request):
        if not getattr(settings, 'AUTO_LANGUAGE_BY_IP', True):
            return
        if request.COOKIES.get('lang_manual'):
            return

        country = geo.country_for_request(request)
        if not country:
            return

        lang = 'fa' if country.upper() == 'IR' else 'en'
        request._ip_language = lang
        # LocaleMiddleware runs after this middleware and reads these cookies,
        # so the language is active for the whole request (templates, messages
        # and JSON APIs alike).
        request.COOKIES[settings.LANGUAGE_COOKIE_NAME] = lang
        request.COOKIES['lang'] = lang
