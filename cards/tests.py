"""Tests for pronunciation (online-first + offline fallback) and uploads."""
import shutil
import tempfile
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Card, CardAudioUpload, LeitnerBox
from .translations import TRANSLATIONS
from . import pronunciation


class PronunciationTestBase(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp(prefix='leitner-test-media-')
        self.override = override_settings(
            MEDIA_ROOT=self.media, PRONUNCIATION_ONLINE=True,
            PRONUNCIATION_FETCH_BATCH=8)
        self.override.enable()
        self.user = get_user_model().objects.create_user(
            username='tester', password='secret')
        self.client.force_login(self.user)
        self.box = LeitnerBox.objects.create(
            owner=self.user, name='Test box', language='en')

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def make_card(self, front='hello', back='سلام', language='en', **extra):
        return Card.objects.create(
            front=front, back=back, language=language, owner=self.user,
            leitner_box=self.box, **extra)


class AccentUploadTests(PronunciationTestBase):
    def test_upload_overrides_only_its_accent(self):
        card = self.make_card(front_audio={'uk': 'pronunciation/generated/uk.wav'})
        upload = SimpleUploadedFile('us.mp3', b'ID3us', content_type='audio/mpeg')
        CardAudioUpload.objects.create(
            card=card, side='front', accent='us', audio=upload)

        urls = Card.objects.get(pk=card.pk).front_audio_urls
        self.assertIn('us', urls)
        self.assertIn('pronunciation/custom/', urls['us'])
        self.assertEqual(urls['uk'],
                         reverse('cards:pronunciation_audio',
                                 kwargs={'path': 'pronunciation/generated/uk.wav'}))

    def test_accent_upload_endpoint(self):
        card = self.make_card()
        url = reverse('cards:card_audio_upload_accent',
                      args=[card.pk, 'front', 'us'])
        upload = SimpleUploadedFile('us.mp3', b'ID3us', content_type='audio/mpeg')
        response = self.client.post(
            url, {'audio': upload, 'next': '/list/'}, follow=True)
        self.assertEqual(response.status_code, 200)
        row = CardAudioUpload.objects.get(card=card, side='front', accent='us')
        self.assertTrue(row.audio.name.startswith('pronunciation/custom/'))

        response = self.client.post(
            url, {'remove': '1', 'next': '/list/'}, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(CardAudioUpload.objects.filter(card=card).exists())

    def test_reverse_card_mirrors_upload(self):
        upload = SimpleUploadedFile('us.mp3', b'ID3us', content_type='audio/mpeg')
        with mock.patch.object(pronunciation, '_fetch_online',
                               return_value=({}, {})):
            self.client.post('/create/', {
                'leitner_box': self.box.pk, 'language': 'en',
                'front': 'cat', 'back': 'گربه', 'reverse': 'on',
                'front_audio_us': upload,
            }, follow=True)

        original = Card.objects.get(leitner_box=self.box, is_reverse=False)
        twin = Card.objects.get(leitner_box=self.box, is_reverse=True)
        front = CardAudioUpload.objects.get(
            card=original, side='front', accent='us')
        back = CardAudioUpload.objects.get(
            card=twin, side='back', accent='us')
        self.assertEqual(front.audio.name, back.audio.name)


class ApplyPronunciationTests(PronunciationTestBase):
    def test_online_results_are_preferred(self):
        card = self.make_card()
        online = ({'us': 'həˈloʊ', 'uk': 'həˈləʊ'},
                  {'us': 'pronunciation/online/us.ogg',
                   'uk': 'pronunciation/online/uk.ogg'})
        with mock.patch.object(pronunciation, '_fetch_online',
                               return_value=online), \
                mock.patch.object(pronunciation, 'synthesize') as synth:
            changed = pronunciation.apply_pronunciation(card)
        self.assertTrue(changed)
        card.refresh_from_db()
        self.assertEqual(card.front_phonetic['us'], 'həˈloʊ')
        self.assertEqual(card.front_audio['us'], 'pronunciation/online/us.ogg')
        synth.assert_not_called()

    def test_offline_fallback_fills_missing_audio(self):
        card = self.make_card()
        with mock.patch.object(pronunciation, '_fetch_online',
                               return_value=({}, {})), \
                mock.patch.object(pronunciation, 'get_ipa',
                                  return_value='həˈloʊ'), \
                mock.patch.object(pronunciation, 'synthesize',
                                  return_value='pronunciation/generated/x.wav'):
            pronunciation.apply_pronunciation(card)
        card.refresh_from_db()
        self.assertEqual(card.front_phonetic['us'], 'həˈloʊ')
        self.assertEqual(card.front_audio['uk'],
                         'pronunciation/generated/x.wav')

    def test_persian_side_gets_no_pronunciation(self):
        card = self.make_card(front='سیب', back='apple')
        with mock.patch.object(pronunciation, '_fetch_online',
                               return_value=({}, {})), \
                mock.patch.object(pronunciation, 'get_ipa',
                                  return_value='x'), \
                mock.patch.object(pronunciation, 'synthesize',
                                  return_value='pronunciation/generated/x.wav'):
            pronunciation.apply_pronunciation(card)
        card.refresh_from_db()
        self.assertEqual(card.front_phonetic, {})
        self.assertTrue(card.back_phonetic)  # English side is processed

    def test_needs_online_download(self):
        card = self.make_card(front_phonetic={'us': 'x', 'uk': 'x'},
                              front_audio={'us': 'pronunciation/online/u.ogg',
                                           'uk': 'pronunciation/online/k.ogg'})
        self.assertFalse(pronunciation.needs_online_download(card))
        card.front_audio = {'us': 'pronunciation/generated/u.wav',
                            'uk': 'pronunciation/online/k.ogg'}
        self.assertTrue(pronunciation.needs_online_download(card))


class FetchButtonTests(PronunciationTestBase):
    def test_batch_button_downloads_missing_pronunciation(self):
        card = self.make_card()

        def fake_fetch(target):
            target.front_phonetic = {'us': 'x', 'uk': 'x'}
            target.front_audio = {'us': 'pronunciation/online/u.ogg',
                                  'uk': 'pronunciation/online/k.ogg'}
            target.save(update_fields=['front_phonetic', 'front_audio'])
            return True

        with mock.patch('cards.views.fetch_online_for_card',
                        side_effect=fake_fetch):
            response = self.client.post(
                reverse('cards:fetch_pronunciations'),
                {'box': self.box.pk, 'next': '/list/'}, follow=True)

        self.assertEqual(response.status_code, 200)
        card.refresh_from_db()
        self.assertEqual(card.front_audio['us'], 'pronunciation/online/u.ogg')

    def test_button_reports_when_nothing_is_missing(self):
        self.make_card(front_phonetic={'us': 'x', 'uk': 'x'},
                       front_audio={'us': 'pronunciation/online/u.ogg',
                                    'uk': 'pronunciation/online/k.ogg'})
        response = self.client.post(
            reverse('cards:fetch_pronunciations'),
            {'box': self.box.pk, 'next': '/list/'}, follow=True)
        self.assertEqual(response.status_code, 200)
        messages = [str(m) for m in response.context['messages']]
        expected = {TRANSLATIONS['en']['online_fetch_all_done'],
                    TRANSLATIONS['fa']['online_fetch_all_done']}
        self.assertTrue(expected & set(messages))


class GermanArticleTests(PronunciationTestBase):
    def test_pronunciation_text_strips_leading_article(self):
        from .text_utils import pronunciation_text
        self.assertEqual(pronunciation_text('der Hund', 'de'), 'Hund')
        self.assertEqual(pronunciation_text('Die Katze', 'de'), 'Katze')
        self.assertEqual(pronunciation_text('ein Haus', 'de'), 'Haus')
        # No article / other language: unchanged.
        self.assertEqual(pronunciation_text('Hund', 'de'), 'Hund')
        self.assertEqual(pronunciation_text('the dog', 'en'), 'the dog')

    def test_get_ipa_and_audio_use_word_only(self):
        with mock.patch.object(pronunciation, 'ESPEAK', '/usr/bin/espeak-ng'), \
                mock.patch.object(pronunciation, '_run') as run:
            run.return_value = mock.Mock(returncode=0, stdout='hʊnt\n', stderr='')
            pronunciation.get_ipa('der Hund', 'de', 'de')
            self.assertEqual(run.call_args[0][0][-1], 'Hund')

    def test_online_lookup_uses_word_only(self):
        from .online_pronunciation import _word
        self.assertEqual(_word('der Hund', 'de'), 'Hund')


class CardEditTests(PronunciationTestBase):
    def test_edit_json_updates_text_and_pronunciation_is_cleared(self):
        card = self.make_card(front='hello', back='سلام',
                              front_phonetic={'us': 'old'})
        with mock.patch('cards.views.apply_pronunciation') as apply:
            response = self.client.post(
                reverse('cards:edit', args=[card.pk]),
                data='{"front": "goodbye", "back": "خداحافظ", "language": "en"}',
                content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['card']['front'], 'goodbye')
        self.assertEqual(data['card']['back'], 'خداحافظ')
        card.refresh_from_db()
        self.assertEqual(card.front, 'goodbye')
        self.assertEqual(card.front_phonetic, {})
        apply.assert_called_once()

    def test_edit_form_redirects_back(self):
        card = self.make_card()
        with mock.patch('cards.views.apply_pronunciation'):
            response = self.client.post(
                reverse('cards:edit', args=[card.pk]),
                {'front': 'new front', 'back': 'new back',
                 'language': 'en', 'next': '/list/?q=new'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, '/list/?q=new')
        card.refresh_from_db()
        self.assertEqual(card.front, 'new front')

    def test_reverse_twin_mirrors_edited_text(self):
        card = self.make_card(front='cat', back='گربه')
        twin = Card.objects.create(
            front='گربه', back='cat', language='en', owner=self.user,
            leitner_box=self.box, is_reverse=True, parent=card)
        with mock.patch('cards.views.apply_pronunciation'):
            self.client.post(reverse('cards:edit', args=[card.pk]), {
                'front': 'dog', 'back': 'سگ', 'language': 'en'})
        twin.refresh_from_db()
        self.assertEqual(twin.front, 'سگ')
        self.assertEqual(twin.back, 'dog')


class CardSearchTests(PronunciationTestBase):
    def test_list_filters_by_front_or_back_word(self):
        self.make_card(front='apple', back='سیب')
        self.make_card(front='book', back='کتاب')
        response = self.client.get(reverse('cards:list'), {'q': 'appl'})
        cards = list(response.context['cards'])
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0].front, 'apple')
        self.assertEqual(response.context['query'], 'appl')

    def test_manage_search_filters_cards(self):
        admin = get_user_model().objects.create_superuser(
            username='root', password='secret', email='root@example.com')
        self.client.force_login(admin)
        self.make_card(front='apple', back='سیب')
        self.make_card(front='book', back='کتاب')
        response = self.client.get(reverse('cards:admin_panel'), {'q': 'book'})
        cards = list(response.context['cards'])
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0].front, 'book')


class ManagePronunciationVisibilityTests(PronunciationTestBase):
    def test_manage_table_does_not_render_pronunciation(self):
        admin = get_user_model().objects.create_superuser(
            username='root2', password='secret', email='root2@example.com')
        self.client.force_login(admin)
        self.make_card(front='hello', back='سلام',
                       front_phonetic={'us': 'həˈloʊ'},
                       front_audio={'us': 'pronunciation/generated/x.wav'})
        response = self.client.get(reverse('cards:admin_panel'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'phonetic-chip')
        self.assertNotContains(response, '/pronunciation/audio/')


class GuideAudioTests(PronunciationTestBase):
    def test_guide_page_has_example_play_buttons(self):
        response = self.client.get(reverse('cards:pronunciation_guide'))
        self.assertContains(response, 'guide-word')
        expected = reverse('cards:pronunciation_word_audio', kwargs={
            'language': 'en', 'accent': 'us', 'word': 'see'})
        self.assertContains(response, expected)

    def test_guide_word_audio_serves_cached_file(self):
        path = 'pronunciation/generated/guide.wav'
        full = __import__('os').path.join(self.media, path)
        __import__('os').makedirs(__import__('os').path.dirname(full), exist_ok=True)
        with open(full, 'wb') as handle:
            handle.write(b'RIFF')
        url = reverse('cards:pronunciation_word_audio', kwargs={
            'language': 'de', 'accent': 'de', 'word': 'Hund'})
        with mock.patch('cards.views.ensure_guide_audio', return_value=path):
            response = self.client.get(url)
        self.assertEqual(response.status_code, 200)


class GuideCompactAudioTests(PronunciationTestBase):
    def test_compact_filter_renders_icon_for_spoken_override(self):
        from .templatetags.i18n_extras import guide_audio_compact
        html = str(guide_audio_compact('REcord|record', 'en'))
        self.assertIn('guide-word-inline', html)
        self.assertIn('REcord', html)
        self.assertIn('/pronunciation/word/en/us/record/', html)
        self.assertIn('is-compact', html)

    def test_guide_sentence_examples_have_audio(self):
        response = self.client.get(reverse('cards:pronunciation_guide'))
        car = reverse('cards:pronunciation_word_audio', kwargs={
            'language': 'en', 'accent': 'uk', 'word': 'car'})
        record = reverse('cards:pronunciation_word_audio', kwargs={
            'language': 'en', 'accent': 'us', 'word': 'record'})
        self.assertContains(response, car)
        self.assertContains(response, record)


class WordLookupTests(PronunciationTestBase):
    def test_lookup_prefers_online_human_recording(self):
        from .word_lookup import lookup_word_pronunciation
        online = ({'us': 'həˈloʊ', 'uk': 'həˈləʊ'},
                  {'us': 'pronunciation/online/us.ogg',
                   'uk': 'pronunciation/online/uk.ogg'})
        with mock.patch('cards.online_pronunciation.fetch_online',
                        return_value=online):
            result = lookup_word_pronunciation('hello', 'en')
        self.assertEqual(result['phonetic']['us'], 'həˈloʊ')
        self.assertEqual(result['audio']['uk'],
                         'pronunciation/online/uk.ogg')
        self.assertTrue(result['used_online'])
        self.assertTrue(result['intonation'])

    def test_lookup_falls_back_to_offline_engine(self):
        from .word_lookup import lookup_word_pronunciation
        with mock.patch('cards.online_pronunciation.fetch_online',
                        return_value=({}, {})), \
                mock.patch('cards.word_lookup.get_ipa',
                           return_value='həˈloʊ'), \
                mock.patch('cards.word_lookup.ensure_guide_audio',
                           return_value='pronunciation/generated/x.wav'):
            result = lookup_word_pronunciation('hello', 'en')
        self.assertFalse(result['used_online'])
        self.assertEqual(result['phonetic']['us'], 'həˈloʊ')
        self.assertEqual(result['audio']['us'],
                         'pronunciation/generated/x.wav')

    def test_lookup_ignores_non_latin_and_unknown_language(self):
        from .word_lookup import lookup_word_pronunciation
        self.assertEqual(lookup_word_pronunciation('سیب', 'en')['phonetic'], {})
        self.assertEqual(lookup_word_pronunciation('hello', 'fr')['phonetic'], {})


class WordLookupApiTests(PronunciationTestBase):
    def test_api_returns_phonetics_and_audio_urls(self):
        payload = {
            'word': 'hello', 'language': 'en',
            'phonetic': {'us': 'həˈloʊ', 'uk': 'həˈləʊ'},
            'audio': {'us': 'pronunciation/online/us.ogg'},
            'intonation': True, 'used_online': True,
        }
        with mock.patch('cards.views.lookup_word_pronunciation',
                        return_value=payload):
            response = self.client.get(
                reverse('cards:api_word_pronunciation'),
                {'word': 'hello', 'language': 'en'})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['phonetic']['uk'], 'həˈləʊ')
        self.assertTrue(data['intonation'])
        self.assertEqual(data['source'], 'online')
        self.assertEqual(
            data['audio']['us'],
            reverse('cards:pronunciation_audio',
                    kwargs={'path': 'pronunciation/online/us.ogg'}))

    def test_api_requires_login(self):
        client = self.client_class()
        response = client.get(reverse('cards:api_word_pronunciation'),
                              {'word': 'hello'})
        self.assertEqual(response.status_code, 302)

    def test_api_handles_empty_word(self):
        response = self.client.get(reverse('cards:api_word_pronunciation'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['phonetic'], {})
        self.assertEqual(data['source'], 'empty')


class WordPreviewTemplateTests(PronunciationTestBase):
    def test_create_page_has_live_preview(self):
        response = self.client.get(reverse('cards:create'))
        self.assertContains(response, 'data-preview-input="frontInput"')
        self.assertContains(response, 'data-preview-input="backInput"')
        self.assertContains(response, 'js/word-preview.js')
        self.assertContains(
            response, reverse('cards:api_word_pronunciation'))
