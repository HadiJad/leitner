from django.conf import settings


class LanguageCookieMiddleware:
    """Keep the project's legacy `lang` cookie in sync with Django i18n."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        legacy = request.COOKIES.get('lang')
        if legacy in ('fa', 'en') and not request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME):
            request.COOKIES[settings.LANGUAGE_COOKIE_NAME] = legacy
        return self.get_response(request)
