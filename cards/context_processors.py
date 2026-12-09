from django.utils import timezone, translation
from .translations import TRANSLATIONS

def lang_context(request):
    code = translation.get_language() or request.COOKIES.get('lang', 'fa')
    lang = 'en' if code.startswith('en') else 'fa'
    return {
        'LANG': lang,
        'T': TRANSLATIONS[lang],
        'current_datetime': timezone.now(),
        'is_admin': request.user.is_authenticated and request.user.is_superuser,
    }
