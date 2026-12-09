from datetime import timedelta
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils import timezone
from django.contrib.auth import get_user_model

User = get_user_model()

# Languages that can be attached to a box or a card. Pronunciation is
# generated only for English and German cards; Persian is the UI language.
LANGUAGE_CHOICES = [
    ('en', 'English'),
    ('de', 'German'),
    ('fa', 'Persian'),
]
LANGUAGE_CODES = {code for code, _label in LANGUAGE_CHOICES}

# Accents that receive a pronunciation for each target language.
ACCENT_ORDER = {'en': ('us', 'uk'), 'de': ('de',)}
ACCENT_LABELS = {'us': 'US', 'uk': 'UK', 'de': 'DE'}

# Legacy global intervals, used only as a fallback for cards that are not
# attached to a LeitnerBox (should not happen after the data migration).
INTERVALS = {1: 0, 2: 3, 3: 7, 4: 14, 5: 30}


class LeitnerBox(models.Model):
    """A user-owned Leitner box for one learning goal.

    Each box has its own five compartments (1..5) and its own review
    intervals (in days) for each compartment. Standard Leitner defaults:
    compartment 1 = now, 2 = 3 days, 3 = 7 days, 4 = 14 days, 5 = 30 days.
    Deleting a box cascades to all of its cards.
    """
    owner = models.ForeignKey(User, on_delete=models.CASCADE,
                              related_name='leitner_boxes',
                              null=True, blank=True, db_index=True)
    name = models.CharField(max_length=120)
    language = models.CharField("Language", max_length=2,
                                choices=LANGUAGE_CHOICES, default='en')
    interval_1 = models.PositiveIntegerField(default=0)   # now
    interval_2 = models.PositiveIntegerField(default=3)   # 3 days
    interval_3 = models.PositiveIntegerField(default=7)   # 7 days
    interval_4 = models.PositiveIntegerField(default=14)  # 14 days
    interval_5 = models.PositiveIntegerField(default=30)  # 30 days
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        u = self.owner.username if self.owner else '—'
        return f"{self.name} ({u})"

    @property
    def intervals(self):
        """Canonical interval mapping {compartment: days} for this box."""
        return {i: getattr(self, f'interval_{i}') for i in range(1, 6)}

    def set_interval(self, compartment, days):
        """Set the interval (in days) of one compartment (1..5)."""
        compartment = max(1, min(5, int(compartment)))
        setattr(self, f'interval_{compartment}', max(0, int(days)))

    def reschedule_compartment(self, compartment, now=None):
        """Recompute next-review dates of this box's cards in one compartment.

        Called when the user edits an interval: every card currently sitting
        in that compartment gets its due_at recalculated from the moment of
        the change, based on the newly chosen interval.
        Returns the number of updated cards.
        """
        now = now or timezone.now()
        days = self.intervals[compartment]
        qs = self.cards.filter(box=compartment)
        return qs.update(due_at=now + timedelta(days=days))


class Card(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cards',
        null=True, blank=True, db_index=True)
    leitner_box = models.ForeignKey(LeitnerBox, on_delete=models.CASCADE,
        related_name='cards', null=True, blank=True, db_index=True,
        verbose_name="Leitner box")
    front = models.TextField("Front")
    back = models.TextField("Back")
    language = models.CharField("Language", max_length=2,
                                choices=LANGUAGE_CHOICES, default='en')
    # Phonetic transcriptions, keyed by accent: {"us": "...", "uk": "..."}
    # for English or {"de": "..."} for German.
    front_phonetic = models.JSONField(default=dict, blank=True)
    back_phonetic = models.JSONField(default=dict, blank=True)
    # Generated local audio paths, relative to MEDIA_ROOT. Same accent keys.
    front_audio = models.JSONField(default=dict, blank=True)
    back_audio = models.JSONField(default=dict, blank=True)
    # Optional user uploads. When present they are offered in addition to the
    # automatically generated audio, so playback never depends on the internet.
    front_custom_audio = models.FileField(
        upload_to='pronunciation/custom/', null=True, blank=True)
    back_custom_audio = models.FileField(
        upload_to='pronunciation/custom/', null=True, blank=True)
    box = models.PositiveSmallIntegerField("Box", default=1)
    due_at = models.DateTimeField("Due at", default=timezone.now)
    created_at = models.DateTimeField("Created at", auto_now_add=True)
    updated_at = models.DateTimeField("Updated at", auto_now=True)
    mastered_at = models.DateTimeField("Mastered at", null=True, blank=True)
    is_reverse = models.BooleanField("Is reverse", default=False)
    parent = models.ForeignKey("self", null=True, blank=True,
        on_delete=models.CASCADE, related_name="reverses")

    class Meta:
        ordering = ["box", "due_at"]

    def __str__(self):
        tag = "[R] " if self.is_reverse else ""
        m = " 👑" if self.mastered_at else ""
        u = self.owner.username if self.owner else "—"
        b = f"{self.leitner_box.name}|{self.box}" if self.leitner_box else str(self.box)
        return f"[{b}] {tag}{self.front[:30]} ({u}){m}"

    @property
    def is_due(self):
        return self.due_at <= timezone.now()

    @property
    def is_mastered(self):
        return self.mastered_at is not None

    def _audio_urls(self, side):
        """Local playback URLs for one side, keyed by accent + 'custom'.

        A user upload for one accent (US / UK / DE) overrides the automatic
        recording for that accent, while the legacy generic upload is exposed
        under the ``custom`` key.
        """
        from django.urls import reverse
        urls = {}
        custom = getattr(self, f'{side}_custom_audio')
        if custom and custom.name:
            urls['custom'] = reverse('cards:pronunciation_audio',
                                     kwargs={'path': custom.name})
        for accent, path in (getattr(self, f'{side}_audio') or {}).items():
            if path:
                urls[accent] = reverse('cards:pronunciation_audio',
                                       kwargs={'path': path})
        relevant = set(self.accents)
        for upload in self.audio_uploads.all():
            if (upload.side == side and upload.accent in relevant
                    and upload.audio and upload.audio.name):
                urls[upload.accent] = reverse(
                    'cards:pronunciation_audio',
                    kwargs={'path': upload.audio.name})
        return urls

    @property
    def accents(self):
        """Accent keys relevant to this card's language (empty for Persian)."""
        return list(ACCENT_ORDER.get(self.language, ()))

    def _custom_uploads(self, side):
        return {upload.accent: upload for upload in self.audio_uploads.all()
                if upload.side == side}

    @property
    def front_custom_uploads(self):
        return self._custom_uploads('front')

    @property
    def back_custom_uploads(self):
        return self._custom_uploads('back')

    @property
    def front_audio_urls(self):
        return self._audio_urls('front')

    @property
    def back_audio_urls(self):
        return self._audio_urls('back')

    def interval_for(self, compartment=None):
        """Review interval (in days) for a compartment, honoring the box settings."""
        compartment = self.box if compartment is None else compartment
        if self.leitner_box_id:
            return self.leitner_box.intervals.get(compartment, INTERVALS.get(compartment, 0))
        return INTERVALS.get(compartment, 0)

    def schedule_review(self, box=None):
        """Set the compartment (optionally) and its canonical next-review date."""
        if box is not None:
            self.box = max(1, min(5, int(box)))
        self.box = max(1, min(5, int(self.box)))
        self.due_at = timezone.now() + timedelta(days=self.interval_for())
        return self.due_at

    def answer(self, correct: bool):
        if correct:
            new_box = min(self.box + 1, 5)
            if new_box == 5 and self.mastered_at is None:
                self.mastered_at = timezone.now()
        else:
            new_box = 1
            self.mastered_at = None
        self.schedule_review(new_box)
        self.save()
        return self.box


class CardAudioUpload(models.Model):
    """A user-uploaded pronunciation file for one side and one accent.

    English cards can have separate US and UK files; German cards have one DE
    file.  Keeping one row per accent means the user can upload or remove each
    accent independently, while the automatic recording stays untouched.
    """

    SIDE_CHOICES = [('front', 'Front'), ('back', 'Back')]
    ACCENT_CHOICES = [('us', 'American'), ('uk', 'British'), ('de', 'German')]

    card = models.ForeignKey(Card, on_delete=models.CASCADE,
                             related_name='audio_uploads')
    side = models.CharField(max_length=5, choices=SIDE_CHOICES)
    accent = models.CharField(max_length=4, choices=ACCENT_CHOICES)
    audio = models.FileField(upload_to='pronunciation/custom/')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('card', 'side', 'accent')
        ordering = ['side', 'accent']

    def __str__(self):
        return f'{self.card_id} {self.side} {self.accent}'

    @property
    def label(self):
        return ACCENT_LABELS.get(self.accent, self.accent.upper())


@receiver(post_delete, sender=CardAudioUpload)
def _delete_orphaned_upload_file(sender, instance, **kwargs):
    """Delete the stored file when no other row or card still uses it.

    Reversed cards intentionally share one file between their two rows, and a
    legacy generic upload may point at the same name, so the file is only
    removed after the last reference disappears (including box/card cascades).
    """
    name = instance.audio.name if instance.audio else ''
    if not name:
        return
    if sender.objects.filter(audio=name).exists():
        return
    if Card.objects.filter(
            models.Q(front_custom_audio=name) | models.Q(back_custom_audio=name)
    ).exists():
        return
    instance.audio.storage.delete(name)
