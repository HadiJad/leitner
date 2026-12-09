from django.core.management.base import BaseCommand

from cards.models import Card
from cards.online_pronunciation import online_available, online_enabled
from cards.pronunciation import (
    fetch_online_for_card, needs_online_download,
)


class Command(BaseCommand):
    help = ('Download human pronunciation audio and IPA from the internet for '
            'English/German cards that do not have an internet recording yet.')

    def add_arguments(self, parser):
        parser.add_argument(
            '--force', action='store_true',
            help='Try every card, even when it already has an online recording.')
        parser.add_argument(
            '--box', type=int, default=None,
            help='Only process cards of this Leitner box id.')
        parser.add_argument(
            '--language', choices=['en', 'de'], default=None,
            help='Only process cards in this language.')
        parser.add_argument(
            '--limit', type=int, default=0,
            help='Maximum number of cards to process (0 = no limit).')

    def handle(self, *args, **options):
        if not online_enabled():
            self.stderr.write(self.style.WARNING(
                'Online pronunciation is disabled (PRONUNCIATION_ONLINE=0).'))
            return

        cards = Card.objects.filter(language__in=('en', 'de'))
        if options['box']:
            cards = cards.filter(leitner_box_id=options['box'])
        if options['language']:
            cards = cards.filter(language=options['language'])

        total = cards.count()
        processed = updated = failed = 0
        limit = max(0, int(options['limit'] or 0))
        for card in cards.iterator():
            if not options['force'] and not needs_online_download(card):
                continue
            if limit and processed >= limit:
                break
            processed += 1
            try:
                if fetch_online_for_card(card):
                    updated += 1
                else:
                    failed += 1
            except Exception:
                failed += 1

        if processed and not updated and not online_available():
            self.stderr.write(self.style.WARNING(
                'No internet connection is available. Offline pronunciation '
                'and manual upload still work; run '
                '"manage.py generate_pronunciations --offline" to fill gaps.'))
        self.stdout.write(self.style.SUCCESS(
            f'Checked {processed} of {total} cards; downloaded online '
            f'pronunciation for {updated}; no result for {failed}.'))
