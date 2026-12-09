"""Refresh German cards whose text starts with an article.

Older versions pronounced and transcribed the whole card side, so ``der Hund``
received audio for "der Hund" instead of "Hund".  This command clears the
affected side and regenerates it with the article-aware logic.  Safe to run on
every upgrade; cards without a leading article are left untouched.
"""
from __future__ import annotations

from django.core.management.base import BaseCommand

from cards.models import Card
from cards.pronunciation import apply_pronunciation
from cards.text_utils import pronunciation_text


class Command(BaseCommand):
    help = ('Re-generate pronunciation for German sides that still include a '
            'leading article (der/die/das/ein/...).')

    def add_arguments(self, parser):
        parser.add_argument(
            '--offline', action='store_true',
            help='Do not use the internet; only run the local espeak-ng engine.')
        parser.add_argument(
            '--box', type=int, default=None,
            help='Only process cards of this Leitner box id.')

    def handle(self, *args, **options):
        cards = Card.objects.filter(language='de')
        if options['box']:
            cards = cards.filter(leitner_box_id=options['box'])

        changed_cards = 0
        for card in cards.iterator():
            touched = False
            for side in ('front', 'back'):
                text = getattr(card, side) or ''
                cleaned = pronunciation_text(text, 'de')
                if text != cleaned and cleaned:
                    setattr(card, f'{side}_phonetic', {})
                    setattr(card, f'{side}_audio', {})
                    touched = True
            if touched:
                card.save(update_fields=[
                    'front_phonetic', 'back_phonetic',
                    'front_audio', 'back_audio',
                ])
                apply_pronunciation(card, online=not options['offline'])
                changed_cards += 1

        self.stdout.write(self.style.SUCCESS(
            f'Refreshed {changed_cards} German card(s) with an article.'))
