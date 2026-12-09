from django.core.management.base import BaseCommand

from cards.models import Card
from cards.pronunciation import (
    apply_pronunciation, espeak_available, online_enabled,
)


class Command(BaseCommand):
    help = ('Generate phonetic transcriptions and audio files for '
            'English/German cards.  Human internet recordings are tried first '
            'unless --offline is given; espeak-ng fills whatever is missing.')

    def add_arguments(self, parser):
        parser.add_argument(
            '--force', action='store_true',
            help='Regenerate phonetics and audio even when they already exist.')
        parser.add_argument(
            '--offline', action='store_true',
            help='Do not use the internet; only run the local espeak-ng engine.')
        parser.add_argument(
            '--box', type=int, default=None,
            help='Only process cards of this Leitner box id.')
        parser.add_argument(
            '--language', choices=['en', 'de', 'fa'], default=None,
            help='Only process cards in this language.')

    def handle(self, *args, **options):
        offline = options['offline']
        use_online = (not offline) and online_enabled()
        if not espeak_available() and not use_online:
            self.stderr.write(self.style.WARNING(
                'espeak-ng is not installed and online pronunciation is '
                'disabled; skipping pronunciation generation. Install it with: '
                'sudo apt install espeak-ng'))
            return

        cards = Card.objects.all()
        if options['box']:
            cards = cards.filter(leitner_box_id=options['box'])
        if options['language']:
            cards = cards.filter(language=options['language'])

        total = cards.count()
        generated = 0
        for card in cards.iterator():
            if apply_pronunciation(card, force=options['force'],
                                   online=use_online):
                generated += 1
                self.stdout.write(f'  card {card.pk}: {card.front[:50]}')
        mode = 'online + offline' if use_online else 'offline only'
        self.stdout.write(self.style.SUCCESS(
            f'Processed {total} cards ({mode}); updated {generated}.'))
