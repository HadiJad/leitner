"""Prepare audio for every example word shown on the pronunciation guide.

The installer calls this command so the guide works immediately: human
recordings are tried first (when online is enabled and a time budget is left),
then the offline ``espeak-ng`` engine fills the rest.  Running it again is safe
and reuses existing files.
"""
from __future__ import annotations

import time

from django.core.management.base import BaseCommand

from cards.guide_audio import GUIDE_EXAMPLES, ensure_guide_audio
from cards.models import ACCENT_ORDER
from cards.online_pronunciation import online_enabled


class Command(BaseCommand):
    help = ('Download/generate pronunciation audio for the example words of '
            'the /pronunciation/ guide (US/UK for English, DE for German).')

    def add_arguments(self, parser):
        parser.add_argument(
            '--offline', action='store_true',
            help='Do not use the internet; only run the local espeak-ng engine.')
        parser.add_argument(
            '--budget', type=int, default=90,
            help='Seconds to spend trying online recordings (default: 90, '
                 '0 = no internet). Offline generation then fills the rest.')

    def handle(self, *args, **options):
        use_online = (not options['offline']) and online_enabled()
        try:
            budget = max(0, int(options['budget'] or 0))
        except (TypeError, ValueError):
            budget = 90
        deadline = time.monotonic() + budget

        total = ready = 0
        for language, words in GUIDE_EXAMPLES.items():
            accents = ACCENT_ORDER.get(language, ())
            for word in words:
                for accent in accents:
                    total += 1
                    try_online = use_online and time.monotonic() < deadline
                    path = ensure_guide_audio(
                        word, language, accent, online=try_online)
                    if path:
                        ready += 1

        mode = 'online + offline' if use_online else 'offline only'
        self.stdout.write(self.style.SUCCESS(
            f'Guide pronunciation: {ready}/{total} files ready ({mode}).'))
