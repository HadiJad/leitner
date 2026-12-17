import json
import mimetypes
import os
import time
from functools import wraps

from django.conf import settings
from django.core.exceptions import PermissionDenied, SuspiciousFileOperation
from django.db import transaction
from django.db.models import Q
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone, translation
from django.utils._os import safe_join
from django.utils.translation import gettext as _
from django.contrib import messages
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.views import LoginView, redirect_to_login
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from .models import (
    Card, CardAudioUpload, LeitnerBox, ACCENT_ORDER, INTERVALS, LANGUAGE_CODES,
)
from .language_utils import clear_language_override, set_language_cookies
from .pronunciation import (
    apply_pronunciation, fetch_online_for_card, needs_online_download,
)
from .online_pronunciation import online_available
from .guide_audio import ensure_guide_audio
from .word_lookup import lookup_word_pronunciation
from .translations import TRANSLATIONS

MAX_INTERVAL_DAYS = 3650
MAX_AUDIO_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB per uploaded file
AUDIO_SIDES = ('front', 'back')


def _safe_return_url(request, default_name='cards:list'):
    """Redirect to a safe local URL from POST/GET ``next``, or a named fallback.

    Only single-slash paths are accepted, which prevents open redirects while
    still returning the user to the filtered card list they came from.
    """
    next_url = request.POST.get('next') or request.GET.get('next')
    if next_url and next_url.startswith('/') and not next_url.startswith('//'):
        return redirect(next_url)
    return redirect(default_name)


def _audio_file_still_used(name):
    """True when any card or accent upload still points at ``name``."""
    if not name:
        return False
    return (
        Card.objects.filter(
            Q(front_custom_audio=name) | Q(back_custom_audio=name)
        ).exists()
        or CardAudioUpload.objects.filter(audio=name).exists()
    )


def _delete_audio_file_if_unused(name):
    if not name or _audio_file_still_used(name):
        return
    storage = CardAudioUpload._meta.get_field('audio').storage
    storage.delete(name)


def _clear_custom_audio(card, field_name):
    """Clear one legacy custom-audio field and delete its file when unused.

    Reversed cards share the same uploaded file (the front of one is the back
    of the other), so the file is only removed from disk when no other card
    still references it.
    """
    field = getattr(card, field_name)
    name = field.name if field else ''
    if not name:
        return
    setattr(card, field_name, None)
    card.save(update_fields=[field_name])
    _delete_audio_file_if_unused(name)


def _reverse_counterpart(card):
    """Return the reversed twin of a card, if one exists."""
    if card.is_reverse and card.parent_id:
        return card.parent
    return card.reverses.first()


def _set_accent_upload_name(card, side, accent, name):
    row, _created = CardAudioUpload.objects.get_or_create(
        card=card, side=side, accent=accent)
    row.audio.name = name
    row.save(update_fields=['audio'])
    return row


def _mirror_accent_upload(card, side, accent, name):
    """Keep the reversed twin's audio paired with the same text.

    The two rows intentionally point at the same file name, so removing one
    side only deletes the file when the other side no longer references it.
    """
    other = _reverse_counterpart(card)
    if not other or not name:
        return
    other_side = 'back' if side == 'front' else 'front'
    _set_accent_upload_name(other, other_side, accent, name)


def _delete_accent_upload(card, side, accent):
    """Remove one accent upload and its mirrored row, keeping shared files."""
    rows = list(CardAudioUpload.objects.filter(
        card=card, side=side, accent=accent))
    other = _reverse_counterpart(card)
    if other:
        other_side = 'back' if side == 'front' else 'front'
        rows += list(CardAudioUpload.objects.filter(
            card=other, side=other_side, accent=accent))
    names = [row.audio.name for row in rows if row.audio and row.audio.name]
    for row in rows:
        row.delete()
    for name in set(names):
        _delete_audio_file_if_unused(name)


def _save_accent_upload(card, side, accent, upload):
    """Create or replace the upload row for one card side and accent."""
    row, _created = CardAudioUpload.objects.get_or_create(
        card=card, side=side, accent=accent)
    old_name = row.audio.name if row.audio else ''
    row.audio.save(upload.name, upload, save=True)
    _mirror_accent_upload(card, side, accent, row.audio.name)
    if old_name and old_name != row.audio.name:
        _delete_audio_file_if_unused(old_name)
    return row



def superuser_required(view_func):
    """Allow access to superusers only; others get 403 (or login)."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not request.user.is_superuser:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)
    return _wrapped


def _audio_upload_error(upload):
    """Return an error key for an invalid upload, or None when it is usable."""
    if not upload:
        return None
    if upload.size > MAX_AUDIO_UPLOAD_BYTES:
        return 'audio_too_large'
    ext = os.path.splitext(upload.name or '')[1].lower()
    if ext not in ('.mp3', '.wav', '.ogg', '.m4a', '.webm', '.aac', '.flac'):
        return 'audio_bad_type'
    return None


def _lang(request):
    code = translation.get_language() or request.COOKIES.get('lang', 'fa')
    return 'en' if code.startswith('en') else 'fa'


def _t(request):
    return TRANSLATIONS[_lang(request)]


def _user_cards(request):
    """Cards visible to current user. Superuser also sees orphaned old data."""
    if request.user.is_superuser:
        return Card.objects.filter(Q(owner=request.user) | Q(owner__isnull=True))
    return Card.objects.filter(owner=request.user)


def _user_boxes(request):
    """Leitner boxes visible to current user. Superuser also sees orphaned boxes."""
    if request.user.is_superuser:
        return LeitnerBox.objects.filter(
            Q(owner=request.user) | Q(owner__isnull=True))
    return LeitnerBox.objects.filter(owner=request.user)


def _get_box(request, pk):
    """Return the requested box if the user owns it or is staff, else None."""
    box = get_object_or_404(LeitnerBox, pk=pk)
    if box.owner != request.user and not request.user.is_superuser:
        return None
    return box


def _deny_box(request):
    messages.error(request, _t(request)['box_forbidden'])
    return redirect('cards:dashboard')


def _reviewable(qs, now=None):
    """Compartment 1 is always reviewable; 2-5 only once due."""
    now = now or timezone.now()
    return qs.filter(Q(box=1) | Q(due_at__lte=now))


def _card_payload(card):
    """JSON representation shared by the review API and the edit endpoint."""
    return {
        'id': card.id, 'front': card.front, 'back': card.back,
        'box': card.box, 'mastered': card.mastered_at is not None,
        'language': card.language,
        'front_phonetic': card.front_phonetic or {},
        'back_phonetic': card.back_phonetic or {},
        'front_audio': card.front_audio_urls,
        'back_audio': card.back_audio_urls,
    }


def _box_stats(box, now=None):
    """Per-compartment stats of one Leitner box (compartments 1..5)."""
    now = now or timezone.now()
    compartments = {}
    for i in range(1, 6):
        qs = box.cards.filter(box=i)
        due = qs.count() if i == 1 else qs.filter(due_at__lte=now).count()
        next_due = None
        if i > 1 and due == 0:
            next_due = qs.filter(due_at__gt=now).order_by('due_at').values_list(
                'due_at', flat=True).first()
        compartments[i] = {'total': qs.count(), 'due': due,
                           'next_due': next_due, 'interval': box.intervals[i]}
    return compartments


def _due_reminders(request, boxes, now=None):
    """Build today's review reminders: one message per box compartment
    that has cards due right now (compartment 1 always, 2-5 when due)."""
    now = now or timezone.now()
    T = _t(request)
    items = []
    for b in boxes:
        for i in range(1, 6):
            qs = b.cards.filter(box=i)
            count = qs.count() if i == 1 else qs.filter(due_at__lte=now).count()
            if count:
                items.append({'text': T['reminder_today'].format(
                    comp=i, name=b.name, count=count)})
    return items


# ---------------------------------------------------------------------------
# Leitner boxes (one box per learning goal)
# ---------------------------------------------------------------------------

@login_required
@ensure_csrf_cookie
def boxes(request):
    """Box overview: every box is one learning goal. The dashboard stays
    uncluttered even with dozens of boxes: each box is a compact card."""
    now = timezone.now()
    user_boxes = _user_boxes(request)
    base = _user_cards(request)
    box_rows = []
    for b in user_boxes:
        cs = b.cards.all()
        box_rows.append({
            'box': b,
            'total': cs.count(),
            'due': _reviewable(cs, now).count(),
            'mastered': cs.filter(mastered_at__isnull=False).count(),
        })
    reminders = []
    if request.session.pop('show_due_popups', False):
        request.session.modified = True
        reminders = _due_reminders(request, user_boxes, now)
    return render(request, 'cards/boxes.html', {
        'box_rows': box_rows,
        'total_boxes': len(box_rows),
        'total_cards': base.count(),
        'total_due': _reviewable(base, now).count(),
        'mastered': base.filter(mastered_at__isnull=False).count(),
        'reminders': reminders,
    })


@login_required
@ensure_csrf_cookie
def box_detail(request, pk):
    """The classic Leitner dashboard, scoped to one box."""
    box = _get_box(request, pk)
    if not box:
        return _deny_box(request)
    base = box.cards.all()
    return render(request, 'cards/box_detail.html', {
        'lb': box,
        'boxes': _box_stats(box),
        'total_cards': base.count(),
        'total_due': _reviewable(base).count(),
        'mastered': base.filter(mastered_at__isnull=False).count(),
    })


@login_required
def box_create(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        language = request.POST.get('language', 'en')
        if language not in LANGUAGE_CODES:
            language = 'en'
        if not name:
            messages.error(request, _t(request)['box_name_required'])
        else:
            box = LeitnerBox.objects.create(owner=request.user, name=name,
                                            language=language)
            messages.success(request, _t(request)['box_created'].format(name=name))
            return redirect('cards:box_detail', pk=box.pk)
    return render(request, 'cards/box_form.html', {'mode': 'create'})


@login_required
def box_settings(request, pk):
    """Rename a box and edit its per-compartment intervals.

    Whenever an interval changes, the next-review date of every card
    currently sitting in that compartment of THIS box is recalculated
    from the moment of the change."""
    box = _get_box(request, pk)
    if not box:
        return _deny_box(request)
    if request.method == 'POST':
        T = _t(request)
        name = request.POST.get('name', '').strip()
        changed = []
        if name and name != box.name:
            box.name = name
        language = request.POST.get('language', box.language)
        if language in LANGUAGE_CODES:
            box.language = language
        for i in range(1, 6):
            raw = request.POST.get(f'interval_{i}', '')
            try:
                days = int(raw)
            except (TypeError, ValueError):
                continue
            days = max(0, min(MAX_INTERVAL_DAYS, days))
            if days != box.intervals[i]:
                box.set_interval(i, days)
                changed.append(i)
        box.save()
        messages.success(request, T['box_updated'].format(name=box.name))
        if changed:
            rescheduled = sum(box.reschedule_compartment(i) for i in changed)
            messages.info(request, T['cards_rescheduled'].format(count=rescheduled))
        return redirect('cards:box_detail', pk=box.pk)
    return render(request, 'cards/box_form.html', {'mode': 'edit', 'lb': box})


@login_required
@require_POST
def box_delete(request, pk):
    """Delete a box together with ALL of its cards (cascade)."""
    box = _get_box(request, pk)
    if not box:
        return _deny_box(request)
    T = _t(request)
    name = box.name
    count = box.cards.count()
    box.delete()
    messages.success(request, T['box_deleted'].format(name=name, count=count))
    return redirect('cards:dashboard')


# ---------------------------------------------------------------------------
# Cards
# ---------------------------------------------------------------------------

@login_required
@require_POST
def reset_cards(request):
    """Reset the cards of ONE box back to compartment 1."""
    T = _t(request)
    box = None
    raw = request.POST.get('box')
    if raw:
        box = _get_box(request, raw)
        if not box:
            return _deny_box(request)
    updated = 0
    with transaction.atomic():
        qs = box.cards.all() if box else Card.objects.filter(owner=request.user)
        for card in qs:
            card.schedule_review(box=1)
            card.mastered_at = None
            card.save()
            updated += 1
    messages.success(request, T['reset_done'].format(count=updated))
    if box:
        return redirect('cards:box_detail', pk=box.pk)
    return redirect('cards:dashboard')


@login_required
def card_create(request):
    user_boxes = LeitnerBox.objects.filter(owner=request.user).order_by('created_at')
    if request.method == 'POST':
        T = _t(request)
        front = request.POST.get('front', '').strip()
        back = request.POST.get('back', '').strip()
        reverse = request.POST.get('reverse') == 'on'
        try:
            box = user_boxes.get(pk=request.POST.get('leitner_box'))
        except (LeitnerBox.DoesNotExist, ValueError, TypeError):
            box = user_boxes.first()
        if not box:
            messages.error(request, T['need_box_first'])
            return redirect('cards:box_create')
        if front and back:
            language = request.POST.get('language') or box.language or 'en'
            if language not in LANGUAGE_CODES:
                language = box.language if box.language in LANGUAGE_CODES else 'en'

            front_upload = request.FILES.get('front_audio')
            back_upload = request.FILES.get('back_audio')
            for upload in (front_upload, back_upload):
                error = _audio_upload_error(upload)
                if error:
                    messages.warning(request, T[error])
                    if upload is front_upload:
                        front_upload = None
                    else:
                        back_upload = None

            # Separate uploads per accent (US/UK for English, DE for German).
            accent_uploads = {}
            for side in AUDIO_SIDES:
                for accent in ACCENT_ORDER.get(language, ()):
                    upload = request.FILES.get(f'{side}_audio_{accent}')
                    error = _audio_upload_error(upload)
                    if error:
                        messages.warning(request, T[error])
                        continue
                    if upload:
                        accent_uploads[(side, accent)] = upload

            card = Card.objects.create(front=front, back=back, language=language,
                                       owner=request.user, leitner_box=box)
            if front_upload or back_upload:
                if front_upload:
                    card.front_custom_audio = front_upload
                if back_upload:
                    card.back_custom_audio = back_upload
                card.save(update_fields=['front_custom_audio', 'back_custom_audio'])

            saved_accents = []
            for (side, accent), upload in accent_uploads.items():
                row = _save_accent_upload(card, side, accent, upload)
                saved_accents.append((side, accent, row.audio.name))

            apply_pronunciation(card)

            if reverse:
                rev = Card.objects.create(front=back, back=front,
                                          is_reverse=True, parent=card,
                                          owner=request.user, leitner_box=box,
                                          language=language)
                # Keep the user's uploaded audio with the text it belongs to.
                if card.front_custom_audio:
                    rev.back_custom_audio.name = card.front_custom_audio.name
                if card.back_custom_audio:
                    rev.front_custom_audio.name = card.back_custom_audio.name
                if rev.front_custom_audio or rev.back_custom_audio:
                    rev.save(update_fields=[
                        'front_custom_audio', 'back_custom_audio'])
                for side, accent, name in saved_accents:
                    other_side = 'back' if side == 'front' else 'front'
                    _set_accent_upload_name(rev, other_side, accent, name)
                apply_pronunciation(rev)

            messages.success(request, T['card_added'].format(name=box.name))
            return redirect('cards:box_detail', pk=box.pk)
        messages.error(request, T['front_back_required'])
    selected = request.GET.get('box') or request.POST.get('leitner_box')
    selected_box_obj = None
    if selected:
        try:
            selected_box_obj = user_boxes.get(pk=selected)
        except (LeitnerBox.DoesNotExist, ValueError, TypeError):
            selected_box_obj = None
    if not selected_box_obj:
        selected_box_obj = user_boxes.first()
    selected_language = (request.POST.get('language')
                         or (selected_box_obj.language if selected_box_obj else 'en'))
    if selected_language not in LANGUAGE_CODES:
        selected_language = 'en'
    return render(request, 'cards/create.html', {
        'user_boxes': user_boxes,
        'selected_box': selected,
        'selected_language': selected_language,
    })


@login_required
def card_list(request):
    qs = (_user_cards(request).select_related('leitner_box', 'owner')
          .prefetch_related('audio_uploads'))
    raw = request.GET.get('box')
    current_box = None
    if raw:
        current_box = _get_box(request, raw)
        if current_box:
            qs = (current_box.cards.all().select_related('owner')
                  .prefetch_related('audio_uploads'))
    query = (request.GET.get('q') or '').strip()
    if query:
        qs = qs.filter(Q(front__icontains=query) | Q(back__icontains=query))
    return render(request, 'cards/list.html', {
        'cards': qs.order_by('box', 'due_at'),
        'user_boxes': _user_boxes(request) if request.user.is_superuser
                      else LeitnerBox.objects.filter(owner=request.user),
        'current_box': current_box,
        'query': query,
    })


@login_required
def card_delete(request, card_id):
    card = get_object_or_404(Card, pk=card_id)
    if card.owner and card.owner != request.user and not request.user.is_superuser:
        return redirect('cards:list')
    card.delete()
    next_url = request.GET.get('next') or request.POST.get('next')
    if next_url and next_url.startswith('/') and not next_url.startswith('//'):
        return redirect(next_url)
    return redirect('cards:list')


def _is_json_request(request):
    return (request.content_type or '').split(';')[0].strip().lower() == \
        'application/json'


def _card_edit_payload(request):
    """Read front/back/language from a JSON or a normal form POST."""
    if _is_json_request(request):
        try:
            data = json.loads(request.body or '{}')
        except (TypeError, ValueError):
            data = {}
        if not isinstance(data, dict):
            data = {}
    else:
        data = request.POST
    return (
        str(data.get('front') or '').strip(),
        str(data.get('back') or '').strip(),
        (data.get('language') or '').strip(),
    )


def _mirror_edited_text(card):
    """Keep the reversed twin in sync after a card's text/language changed."""
    other = _reverse_counterpart(card)
    if not other:
        return
    other.front = card.back
    other.back = card.front
    other.language = card.language
    for side in ('front', 'back'):
        setattr(other, f'{side}_phonetic', {})
        setattr(other, f'{side}_audio', {})
    other.save(update_fields=[
        'front', 'back', 'language',
        'front_phonetic', 'back_phonetic', 'front_audio', 'back_audio',
    ])
    apply_pronunciation(other)


@login_required
@require_POST
def card_edit(request, card_id):
    """Edit a card's question/answer (and language) from any page.

    Used by the inline edit forms on **All Cards** and **/manage/**, and by the
    pencil button inside the study overlay (which posts JSON).  Pronunciation
    is regenerated for the side(s) whose text changed, so the audio always
    matches the edited word.  The reversed twin is updated automatically.
    """
    card = get_object_or_404(Card, pk=card_id)
    T = _t(request)
    wants_json = _is_json_request(request)
    if card.owner and card.owner != request.user and not request.user.is_superuser:
        if wants_json:
            return JsonResponse(
                {'error': 'forbidden', 'message': T['forbidden']}, status=403)
        return _safe_return_url(request, 'cards:list')

    front, back, language = _card_edit_payload(request)
    if not front or not back:
        if wants_json:
            return JsonResponse(
                {'error': 'required', 'message': T['front_back_required']},
                status=400)
        messages.error(request, T['front_back_required'])
        return _safe_return_url(request, 'cards:list')

    if language not in LANGUAGE_CODES:
        language = card.language

    changed_sides = set()
    if front != card.front:
        card.front = front
        changed_sides.add('front')
    if back != card.back:
        card.back = back
        changed_sides.add('back')
    language_changed = language != card.language
    if language_changed:
        card.language = language
        changed_sides.update(('front', 'back'))

    if changed_sides:
        for side in changed_sides:
            setattr(card, f'{side}_phonetic', {})
            setattr(card, f'{side}_audio', {})
        card.save(update_fields=[
            'front', 'back', 'language',
            'front_phonetic', 'back_phonetic', 'front_audio', 'back_audio',
        ])
        apply_pronunciation(card)
        _mirror_edited_text(card)
        messages.success(request, T['edit_saved'])
    else:
        messages.info(request, T['edit_no_changes'])

    if wants_json:
        card.refresh_from_db()
        return JsonResponse({'ok': True, 'card': _card_payload(card)})
    return _safe_return_url(request, 'cards:list')


@login_required
@require_POST
def card_audio_upload(request, card_id, side, accent=None):
    """Attach, replace or remove a user's own pronunciation file.

    With an ``accent`` (``us``, ``uk`` or ``de``) the file is stored separately
    for that accent, so English cards can have different American and British
    uploads.  Without an accent the legacy generic custom-audio field is used.

    This is the manual fallback for every card: it works when neither the
    internet nor ``espeak-ng`` is available, or when the user simply prefers a
    different voice. The automatic pronunciation (if any) is kept alongside the
    uploaded file.
    """
    if side not in AUDIO_SIDES:
        raise Http404
    card = get_object_or_404(Card, pk=card_id)
    if card.owner and card.owner != request.user and not request.user.is_superuser:
        messages.error(request, _t(request)['forbidden'])
        return _safe_return_url(request)

    T = _t(request)

    if accent is not None:
        if accent not in ACCENT_ORDER.get(card.language, ()):
            messages.error(request, T['audio_bad_accent'])
            return _safe_return_url(request)

        if request.POST.get('remove') == '1':
            _delete_accent_upload(card, side, accent)
            messages.success(request, T['audio_removed'])
            return _safe_return_url(request)

        upload = request.FILES.get('audio')
        if not upload:
            messages.error(request, T['audio_file_required'])
            return _safe_return_url(request)
        error = _audio_upload_error(upload)
        if error:
            messages.error(request, T[error])
            return _safe_return_url(request)

        _save_accent_upload(card, side, accent, upload)
        messages.success(request, T['audio_uploaded'])
        return _safe_return_url(request)

    # Legacy generic upload (kept for old links and existing files).
    field_name = f'{side}_custom_audio'
    field = getattr(card, field_name)

    if request.POST.get('remove') == '1':
        if field and field.name:
            _clear_custom_audio(card, field_name)
            messages.success(request, T['audio_removed'])
        return _safe_return_url(request)

    upload = request.FILES.get('audio')
    if not upload:
        messages.error(request, T['audio_file_required'])
        return _safe_return_url(request)

    error = _audio_upload_error(upload)
    if error:
        messages.error(request, T[error])
        return _safe_return_url(request)

    # Delete the previous custom file before storing the replacement, so the
    # media directory does not slowly fill up with orphaned audio.
    if field and field.name:
        _clear_custom_audio(card, field_name)
    getattr(card, field_name).save(upload.name, upload, save=True)
    messages.success(request, T['audio_uploaded'])
    return _safe_return_url(request)



@login_required
@require_POST
def fetch_pronunciations(request):
    """Download internet phonetics/audio for cards that still lack them.

    The work is intentionally bounded: one click processes a small batch
    (``PRONUNCIATION_FETCH_BATCH``) so the request stays well below the Gunicorn
    timeout even on a slow connection.  The user can click again for the rest.
    """
    T = _t(request)
    if not getattr(settings, 'PRONUNCIATION_ONLINE', True):
        messages.warning(request, T['online_disabled'])
        return _safe_return_url(request, 'cards:list')

    qs = _user_cards(request).filter(
        language__in=('en', 'de')).prefetch_related('audio_uploads')
    raw_box = request.POST.get('box')
    if raw_box:
        box = _get_box(request, raw_box)
        if not box:
            return _deny_box(request)
        qs = box.cards.filter(
            language__in=('en', 'de')).prefetch_related('audio_uploads')

    try:
        limit = max(1, int(getattr(
            settings, 'PRONUNCIATION_FETCH_BATCH', 8)))
    except (TypeError, ValueError):
        limit = 8
    try:
        budget = max(5, int(getattr(
            settings, 'PRONUNCIATION_FETCH_SECONDS', 20)))
    except (TypeError, ValueError):
        budget = 20
    deadline = time.monotonic() + budget

    processed = updated = 0
    for card in qs.iterator():
        if time.monotonic() >= deadline:
            break
        if not needs_online_download(card):
            continue
        if processed >= limit:
            break
        processed += 1
        try:
            if fetch_online_for_card(card):
                updated += 1
        except Exception:
            # A single unsupported word must never break the whole batch.
            continue

    remaining = sum(1 for card in qs if needs_online_download(card))
    if updated:
        messages.success(request, T['online_fetch_done'].format(
            updated=updated, remaining=remaining))
    elif not processed and not remaining:
        messages.success(request, T['online_fetch_all_done'])
    elif not online_available():
        messages.warning(request, T['online_unavailable'])
    else:
        messages.info(request, T['online_fetch_none'])
    return _safe_return_url(request, 'cards:list')


@login_required
def pronunciation_guide(request):
    return render(request, 'cards/pronunciation_guide.html')


@login_required
def api_word_pronunciation(request):
    """Live phonetics + US/UK (or DE) audio for the word being typed.

    The New-card form calls this while the user types, so the pronunciation is
    visible before saving.  It uses the same downloader/cache as a saved card;
    the card save then reuses the files, and everything keeps working offline.
    """
    language = (request.GET.get('language') or 'en').strip().lower()
    if language not in ('en', 'de'):
        language = 'en'
    word = ' '.join((request.GET.get('word') or '').split())[:80]
    if not word:
        return JsonResponse({
            'word': '', 'language': language, 'phonetic': {}, 'audio': {},
            'intonation': False, 'source': 'empty',
        })

    result = lookup_word_pronunciation(word, language)
    audio = {
        accent: reverse('cards:pronunciation_audio', kwargs={'path': path})
        for accent, path in result['audio'].items() if path
    }
    if result['used_online']:
        source = 'online'
    elif result['phonetic'] or audio:
        source = 'offline'
    else:
        source = 'none'
    return JsonResponse({
        'word': result['word'],
        'language': language,
        'phonetic': result['phonetic'],
        'audio': audio,
        'intonation': result['intonation'],
        'source': source,
    })


@login_required
def pronunciation_audio(request, path):
    """Serve generated/custom pronunciation audio from MEDIA_ROOT.

    Serving through Django keeps the feature working on a local network with
    Gunicorn/WhiteNoise only (no nginx or internet access required).
    """
    try:
        full_path = safe_join(settings.MEDIA_ROOT, path)
    except (ValueError, SuspiciousFileOperation):
        raise Http404
    if not full_path or not os.path.isfile(full_path):
        raise Http404
    content_type = mimetypes.guess_type(full_path)[0] or 'application/octet-stream'
    return FileResponse(open(full_path, 'rb'), content_type=content_type)


@login_required
def pronunciation_word_audio(request, language, accent, word):
    """Play one example word of the pronunciation guide.

    Human recordings are downloaded on first use when the internet is
    available; otherwise the local espeak-ng WAV is created and cached.  The
    response is a normal audio file served from this server, so later plays
    work fully offline.
    """
    if language not in ('en', 'de') or accent not in ACCENT_ORDER.get(
            language, ()):
        raise Http404
    path = ensure_guide_audio(word, language, accent)
    if not path:
        raise Http404
    return pronunciation_audio(request, path)


# ---------------------------------------------------------------------------
# Auth / language
# ---------------------------------------------------------------------------

@require_POST
def logout_view(request):
    timed_out = request.POST.get('timeout') == '1'
    auth_logout(request)
    if timed_out:
        messages.info(request, _("You have been signed out due to inactivity."))
    else:
        messages.success(request, _("You have been signed out."))
    return redirect('login')


class LoginWithReminderView(LoginView):
    """Standard login; flags the session so the box overview shows
    today's review pop-ups right after signing in."""
    template_name = 'cards/login.html'

    def form_valid(self, form):
        response = super().form_valid(form)
        self.request.session['show_due_popups'] = True
        return response


def set_lang(request):
    lang = request.GET.get('lang') or request.POST.get('lang') or 'fa'
    next_url = request.GET.get('next') or request.POST.get('next') or request.META.get('HTTP_REFERER') or '/'

    # ``?lang=auto`` removes the manual override and lets the next request be
    # detected from the visitor's IP again.
    if lang == 'auto':
        response = redirect(next_url)
        return clear_language_override(response)

    if lang not in ('fa', 'en'):
        lang = 'fa'
    translation.activate(lang)
    response = redirect(next_url)
    return set_language_cookies(response, lang, manual=True)


# ---------------------------------------------------------------------------
# PWA: web app manifest + root-scoped service worker
# ---------------------------------------------------------------------------

def pwa_manifest(request):
    """Language-aware web app manifest (Persian RTL / English LTR)."""
    lang = _lang(request)
    T = TRANSLATIONS[lang]
    rtl = lang == 'fa'
    icons = [
        {'src': static('icons/icon-192.png'), 'sizes': '192x192',
         'type': 'image/png', 'purpose': 'any'},
        {'src': static('icons/icon-512.png'), 'sizes': '512x512',
         'type': 'image/png', 'purpose': 'any'},
        {'src': static('icons/icon-maskable-512.png'), 'sizes': '512x512',
         'type': 'image/png', 'purpose': 'maskable'},
    ]
    shortcuts = [
        {'name': T['my_boxes'], 'url': '/',
         'icons': [{'src': static('icons/icon-192.png'),
                    'sizes': '192x192', 'type': 'image/png'}]},
        {'name': T['new_card'], 'url': '/create/',
         'icons': [{'src': static('icons/icon-192.png'),
                    'sizes': '192x192', 'type': 'image/png'}]},
        {'name': T['all_cards'], 'url': '/list/',
         'icons': [{'src': static('icons/icon-192.png'),
                    'sizes': '192x192', 'type': 'image/png'}]},
        {'name': T['pronunciation_guide'], 'url': '/pronunciation/',
         'icons': [{'src': static('icons/icon-192.png'),
                    'sizes': '192x192', 'type': 'image/png'}]},
    ]
    data = {
        'id': '/',
        'name': T['app_title'],
        'short_name': 'Leitner',
        'description': T['pwa_description'],
        'lang': 'fa' if rtl else 'en',
        'dir': 'rtl' if rtl else 'ltr',
        'start_url': '/',
        'scope': '/',
        'display': 'standalone',
        'display_override': ['standalone', 'minimal-ui'],
        'orientation': 'any',
        'background_color': '#0f172a',
        'theme_color': '#1e1b4b',
        'categories': ['education', 'productivity'],
        'prefer_related_applications': False,
        'icons': icons,
        'shortcuts': shortcuts,
    }
    return JsonResponse(data, content_type='application/manifest+json')


def service_worker(request):
    """Serve the service worker from the site root.

    A service worker can only control the whole site when it is served from
    the root path (or with ``Service-Worker-Allowed``).  Serving it here also
    guarantees the correct MIME type and avoids a stale cached copy.
    """
    path = settings.BASE_DIR / 'static' / 'js' / 'sw.js'
    try:
        handle = open(path, 'rb')
    except OSError:
        raise Http404
    response = FileResponse(handle, content_type='application/javascript')
    response['Service-Worker-Allowed'] = '/'
    response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    return response


# ---------------------------------------------------------------------------
# APIs (study session)
# ---------------------------------------------------------------------------

@login_required
def api_due_cards(request):
    now = timezone.now()
    admin = request.GET.get('admin') == '1' and request.user.is_superuser
    box_param = request.GET.get('box')
    lb_param = request.GET.get('lb')
    if admin:
        qs = (Card.objects.all().select_related('leitner_box')
              .prefetch_related('audio_uploads').order_by('box', 'due_at'))
    elif lb_param:
        lb = _get_box(request, lb_param)
        if not lb:
            return JsonResponse({'cards': []}, status=403)
        qs = _reviewable(lb.cards.all().prefetch_related('audio_uploads'), now)
    else:
        qs = _reviewable(
            _user_cards(request).prefetch_related('audio_uploads'), now)
    if box_param:
        try: qs = qs.filter(box=int(box_param))
        except ValueError: pass
    return JsonResponse({'cards': [_card_payload(c) for c in qs]})


@login_required
@require_POST
def api_answer(request, card_id):
    card = get_object_or_404(Card, pk=card_id)
    if card.owner and card.owner != request.user and not request.user.is_superuser:
        return JsonResponse({
            'error': 'forbidden',
            'message': TRANSLATIONS[_lang(request)]['forbidden'],
        }, status=403)
    data = json.loads(request.body or '{}')
    admin_mode = bool(data.get('admin')) and request.user.is_superuser
    if not admin_mode and card.box > 1 and card.due_at > timezone.now():
        return JsonResponse({
            'error': 'not_due',
            'message': TRANSLATIONS[_lang(request)]['not_due'],
        }, status=403)
    new_box = card.answer(bool(data.get('correct')))
    return JsonResponse({
        'box': new_box, 'correct': bool(data.get('correct')),
        'mastered': card.mastered_at is not None,
        'due_at': card.due_at.isoformat(),
    })


@login_required
def api_box_data(request):
    now = timezone.now()
    lb_param = request.GET.get('lb')
    if lb_param:
        lb = _get_box(request, lb_param)
        if not lb:
            return JsonResponse({'boxes': {}}, status=403)
        data = {str(i): {'total': s['total'], 'due': s['due']}
                for i, s in _box_stats(lb, now).items()}
        return JsonResponse({'boxes': data})
    base = _user_cards(request)
    data = {}
    for i in range(1, 6):
        qs = base.filter(box=i)
        due = qs.count() if i == 1 else qs.filter(due_at__lte=now).count()
        data[str(i)] = {'total': qs.count(), 'due': due}
    return JsonResponse({'boxes': data})


# ---------------------------------------------------------------------------
# Admin (staff) panel: full access to every user's boxes and cards
# ---------------------------------------------------------------------------

@superuser_required
def admin_panel(request):
    boxes_list = []
    for b in LeitnerBox.objects.select_related('owner').all():
        cs = b.cards.all()
        boxes_list.append({
            'box': b,
            'total': cs.count(),
            'due': _reviewable(cs).count(),
            'mastered': cs.filter(mastered_at__isnull=False).count(),
        })
    cards = (Card.objects.select_related('owner', 'leitner_box')
             .order_by('box', 'due_at'))
    raw = request.GET.get('lb')
    current_box = None
    if raw:
        try:
            current_box = LeitnerBox.objects.get(pk=raw)
            cards = cards.filter(leitner_box=current_box)
        except (LeitnerBox.DoesNotExist, ValueError):
            current_box = None
    query = (request.GET.get('q') or '').strip()
    if query:
        cards = cards.filter(Q(front__icontains=query) | Q(back__icontains=query))
    return render(request, 'cards/admin_panel.html', {
        'boxes_list': boxes_list,
        'cards': cards,
        'all_boxes': LeitnerBox.objects.select_related('owner').order_by('name'),
        'current_box': current_box,
        'query': query,
    })


@superuser_required
@require_POST
def admin_move_card(request, card_id):
    card = get_object_or_404(Card, pk=card_id)
    try:
        new_box = int(request.POST.get('box', 1))
        card.schedule_review(max(1, min(5, new_box)))
        if card.box < 5:
            card.mastered_at = None
        card.save()
    except (ValueError, TypeError):
        pass
    return redirect('cards:admin_panel')
