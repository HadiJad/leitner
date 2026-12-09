from django.apps import AppConfig


class CardsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'cards'
    verbose_name = 'Leitner Box'

    def ready(self):
        # Django 4.2's BaseContext.__copy__ uses copy(super()), which returns
        # the super proxy itself on Python 3.14 and breaks every admin
        # changelist/add page. Replace it with an equivalent safe copy.
        import sys
        if sys.version_info >= (3, 14):
            from django.template.context import BaseContext

            def _safe_copy(self):
                duplicate = self.__class__.__new__(self.__class__)
                duplicate.__dict__ = self.__dict__.copy()
                duplicate.dicts = self.dicts[:]
                return duplicate

            BaseContext.__copy__ = _safe_copy
