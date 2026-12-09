from django.contrib import admin
from django.utils.translation import gettext_lazy as _, get_language

from .models import Card, CardAudioUpload, LeitnerBox
from .pronunciation import apply_pronunciation, fetch_online_for_card
from .templatetags.i18n_extras import fmt_dt


def _date_lang():
    return 'en' if (get_language() or '').startswith('en') else 'fa'


@admin.register(LeitnerBox)
class LeitnerBoxAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'owner', 'language', 'interval_1', 'interval_2',
                    'interval_3', 'interval_4', 'interval_5',
                    'created_at_display')
    list_filter = ('owner', 'language')
    search_fields = ('name',)
    raw_id_fields = ('owner',)

    @admin.display(description=_('Created at'), ordering='created_at')
    def created_at_display(self, obj):
        return fmt_dt(obj.created_at, _date_lang())


class CardAudioUploadInline(admin.TabularInline):
    model = CardAudioUpload
    extra = 0


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    list_display = ('id', 'front', 'owner', 'leitner_box', 'language', 'box',
                    'due_at_display', 'mastered_at_display', 'is_reverse')
    list_filter = ('box', 'is_reverse', 'owner', 'leitner_box', 'language')
    search_fields = ('front', 'back')
    raw_id_fields = ('owner', 'parent', 'leitner_box')
    inlines = (CardAudioUploadInline,)
    actions = ('regenerate_pronunciation', 'fetch_online_pronunciation')

    def save_model(self, request, obj, form, change):
        if not change or 'box' in form.changed_data:
            obj.schedule_review()
        super().save_model(request, obj, form, change)
        changed = set(form.changed_data)
        if not change or changed & {'front', 'back', 'language'}:
            apply_pronunciation(obj, force=True)

    @admin.action(description=_('Regenerate phonetics and pronunciation audio'))
    def regenerate_pronunciation(self, request, queryset):
        updated = sum(1 for card in queryset if apply_pronunciation(card, force=True))
        self.message_user(request, _('%(count)s cards updated.') % {'count': updated})

    @admin.action(description=_('Download online pronunciations (US/UK/DE)'))
    def fetch_online_pronunciation(self, request, queryset):
        updated = sum(1 for card in queryset if fetch_online_for_card(card))
        self.message_user(request, _('%(count)s cards updated.') % {'count': updated})

    @admin.display(description=_('Due at'), ordering='due_at')
    def due_at_display(self, obj):
        return fmt_dt(obj.due_at, _date_lang())

    @admin.display(description=_('Mastered at'), ordering='mastered_at')
    def mastered_at_display(self, obj):
        return fmt_dt(obj.mastered_at, _date_lang())


@admin.register(CardAudioUpload)
class CardAudioUploadAdmin(admin.ModelAdmin):
    list_display = ('id', 'card', 'side', 'accent', 'audio', 'created_at')
    list_filter = ('side', 'accent')
    raw_id_fields = ('card',)
    search_fields = ('card__front', 'card__back')
