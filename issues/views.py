import json
import re
from io import BytesIO

import qrcode
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_GET, require_POST
from qrcode.image.svg import SvgPathImage

from core.i18n import get_lang, pick
from core.ratelimit import ratelimit

from . import services
from .forms import DisputeForm, FlagForm, OwnerInfoForm, ReportForm, TrackForm
from .models import Category, Issue, IssueMedia, PUBLIC_STATUSES, Status, Tole
from .stats import public_stats
from .validators import validate_media_files
from django.conf import settings

SESSION_KEY = 'owned_issues'
SORTS = {'newest': '-created_at', 'oldest': 'created_at', 'updated': '-updated_at'}


# ---------- ownership helpers (guests are remembered in the session) ----------
def remember_issue(request, issue):
    owned = request.session.get(SESSION_KEY, [])
    if issue.tracking_code not in owned:
        owned.append(issue.tracking_code)
        request.session[SESSION_KEY] = owned


def is_owner(request, issue):
    if request.user.is_authenticated and issue.reporter_id == request.user.id:
        return True
    return issue.tracking_code in request.session.get(SESSION_KEY, [])


def _digits(text):
    return re.sub(r'\D', '', text or '')


# ---------- report flow ----------
@ratelimit('report', 20, 3600)
def report(request):
    initial = {}
    if request.user.is_authenticated:
        profile = getattr(request.user, 'profile', None)
        initial = {'reporter_name': request.user.get_full_name() or request.user.username,
                   'reporter_email': request.user.email, 'reporter_phone': profile.phone if profile else ''}
    form = ReportForm(request.POST or None, initial=initial)
    ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest'
    file_errors = []

    if request.method == 'POST':
        if request.POST.get('website'):  # honeypot: real people never fill this hidden field
            return redirect('core:home')
        valid_pairs, file_errors = validate_media_files(request.FILES.getlist('media'))
        if form.is_valid() and not file_errors:
            issue = services.create_issue(form.cleaned_data, valid_pairs, request.user)
            remember_issue(request, issue)
            url = reverse('issues:report_success', args=[issue.tracking_code])
            return JsonResponse({'ok': True, 'redirect': url}) if ajax else redirect(url)
        if ajax:
            errors = {k: [str(e) for e in v] for k, v in form.errors.items()}
            if file_errors:
                errors['media'] = file_errors
            return JsonResponse({'ok': False, 'errors': errors}, status=400)

    return render(request, 'issues/issue_form.html', {
        'form': form, 'file_errors': file_errors, 'categories': Category.objects.filter(is_active=True),
        'toles': Tole.objects.filter(ward=4),
        'max_image': settings.UPLOAD_MAX_IMAGE_MB, 'max_video': settings.UPLOAD_MAX_VIDEO_MB,
        'max_files': settings.UPLOAD_MAX_FILES,
    })


def report_success(request, code):
    issue = get_object_or_404(Issue, tracking_code=code)
    if not is_owner(request, issue):
        return redirect('issues:track')
    return render(request, 'issues/report_success.html', {'issue': issue})


@ratelimit('track', 20, 3600)
def track(request):
    form = TrackForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        code = form.cleaned_data['code'].strip().upper()
        phone = _digits(form.cleaned_data['phone'])
        issue = Issue.objects.filter(tracking_code=code).first()
        stored = _digits(issue.reporter_phone) if issue else ''
        if issue and phone and stored and (stored.endswith(phone[-10:]) or phone.endswith(stored[-10:])):
            remember_issue(request, issue)
            return redirect('issues:track_detail', code=issue.tracking_code)
        messages.error(request, pick(get_lang(request), 'कोड र फोन नम्बर मिलेन। फेरि जाँच गर्नुहोस्।',
                                     'Code and phone number did not match. Please check and try again.'))
    return render(request, 'issues/track.html', {'form': form})


def owner_issue_response(request, issue):
    """Private page for the reporter: full timeline, answer info requests, confirm/dispute fixes."""
    lang = get_lang(request)
    info_form, dispute_form = OwnerInfoForm(), DisputeForm()
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add_info' and issue.status == Status.NEEDS_INFO:
            info_form = OwnerInfoForm(request.POST)
            pairs, errs = validate_media_files(request.FILES.getlist('media'))
            if info_form.is_valid() and not errs:
                services.owner_add_info(issue, request.user, info_form.cleaned_data['message'], pairs)
                messages.success(request, pick(lang, 'थप जानकारी पठाइयो। धन्यवाद!', 'Information sent. Thank you!'))
                return redirect(request.path)
            for e in errs:
                messages.error(request, e)
        elif action == 'confirm' and issue.status == Status.RESOLVED:
            services.citizen_confirm(issue, request.user)
            messages.success(request, pick(lang, 'समाधान पुष्टि गर्नुभएकोमा धन्यवाद।', 'Thanks for confirming the fix.'))
            return redirect(request.path)
        elif action == 'dispute' and issue.status == Status.RESOLVED:
            dispute_form = DisputeForm(request.POST)
            if dispute_form.is_valid():
                services.citizen_dispute(issue, dispute_form.cleaned_data['reason'], request.user)
                messages.info(request, pick(lang, 'तपाईंको असहमति दर्ता भयो। काम फेरि सुरु हुनेछ।',
                                            'Your objection was recorded. The issue is back in progress.'))
                return redirect(request.path)
    return render(request, 'dashboard/my_report.html', {
        'issue': issue, 'updates': issue.updates.prefetch_related('media'),
        'responses': issue.responses.select_related('representative'),
        'media': issue.media.all(), 'info_form': info_form, 'dispute_form': dispute_form,
    })


def track_detail(request, code):
    issue = get_object_or_404(Issue.objects.select_related('category', 'tole'), tracking_code=code)
    if not is_owner(request, issue):
        return redirect('issues:track')
    return owner_issue_response(request, issue)


# ---------- listing ----------
def filter_public_issues(params):
    qs = Issue.objects.public().select_related('category', 'tole').prefetch_related('media')
    q = (params.get('q') or '').strip()
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(address__icontains=q)
                       | Q(tole__name_ne__icontains=q) | Q(tole__name_en__icontains=q) | Q(tole_text__icontains=q)
                       | Q(category__name_ne__icontains=q) | Q(category__name_en__icontains=q)
                       | Q(tracking_code__icontains=q))
    if params.get('category'):
        qs = qs.filter(category__slug=params['category'])
    if params.get('status') in [s.value for s in PUBLIC_STATUSES]:
        qs = qs.filter(status=params['status'])
    if params.get('ward', '').isdigit():
        qs = qs.filter(ward=int(params['ward']))
    if params.get('tole', '').isdigit():
        qs = qs.filter(tole_id=int(params['tole']))
    df, dt = parse_date(params.get('date_from') or ''), parse_date(params.get('date_to') or '')
    if df:
        qs = qs.filter(created_at__date__gte=df)
    if dt:
        qs = qs.filter(created_at__date__lte=dt)
    return qs


def issue_list(request):
    qs = filter_public_issues(request.GET).order_by(SORTS.get(request.GET.get('sort'), '-created_at'))
    page = Paginator(qs, settings.PAGE_SIZE).get_page(request.GET.get('page'))
    return render(request, 'issues/issue_list.html', {
        'page': page, 'total': page.paginator.count, 'categories': Category.objects.filter(is_active=True),
        'toles': Tole.objects.filter(ward=4), 'statuses': PUBLIC_STATUSES, 'params': request.GET,
    })


def issue_detail(request, slug):
    issue = get_object_or_404(Issue.objects.select_related('category', 'tole', 'duplicate_of'), slug=slug)
    staff = request.user.is_authenticated and request.user.is_staff
    owner = is_owner(request, issue)
    if not (issue.is_publicly_visible or staff or owner):
        raise Http404
    media = list(issue.media.all())
    gallery = [m for m in media if m.stage != IssueMedia.Stage.AFTER]
    after = [m for m in media if m.stage == IssueMedia.Stage.AFTER]
    before_img = next((m for m in gallery if m.is_image and m.stage == 'BEFORE'), None) or \
        next((m for m in gallery if m.is_image), None)
    after_img = next((m for m in after if m.is_image), None)
    related = (Issue.objects.public().filter(Q(category=issue.category) | Q(tole=issue.tole))
               .exclude(pk=issue.pk).select_related('category', 'tole').prefetch_related('media')
               .distinct().order_by('-created_at')[:3])
    page_url = request.build_absolute_uri(issue.get_absolute_url())
    jsonld = ''
    if issue.is_publicly_visible:
        jsonld = json.dumps({
            '@context': 'https://schema.org', '@type': 'Report', 'name': issue.title,
            'description': issue.description[:300], 'url': page_url,
            'datePublished': issue.created_at.isoformat(),
            'about': issue.category.name_en,
            'locationCreated': {'@type': 'Place', 'name': f'Ward {issue.ward}, {issue.municipality}'},
        }, ensure_ascii=False).replace('<', '\\u003c')
    return render(request, 'issues/issue_detail.html', {
        'jsonld': jsonld,
        'issue': issue, 'gallery': gallery, 'after_media': after,
        'compare': (before_img, after_img) if before_img and after_img else None,
        'updates': issue.updates.filter(is_public=True).prefetch_related('media'),
        'responses': issue.responses.select_related('representative'),
        'related': related, 'page_url': page_url, 'is_owner': owner, 'is_staff_view': staff,
        'flag_form': FlagForm(),
        'og_image': request.build_absolute_uri(issue.cover.thumb_url) if issue.cover else '',
    })


@require_POST
@ratelimit('flag', 10, 3600)
def issue_flag(request, slug):
    issue = get_object_or_404(Issue.objects.public(), slug=slug)
    form = FlagForm(request.POST)
    lang = get_lang(request)
    if form.is_valid():
        flag = form.save(commit=False)
        flag.issue = issue
        flag.reported_by = request.user if request.user.is_authenticated else None
        flag.save()
        messages.success(request, pick(lang, 'रिपोर्ट गर्नुभएकोमा धन्यवाद। समीक्षकले हेर्नेछन्।',
                                       'Thank you. A moderator will review this.'))
    else:
        messages.error(request, pick(lang, 'कारण छान्नुहोस्।', 'Please choose a reason.'))
    return redirect(issue.get_absolute_url())


@require_GET
def issue_qr(request, slug):
    issue = get_object_or_404(Issue.objects.public(), slug=slug)
    img = qrcode.make(request.build_absolute_uri(issue.get_absolute_url()), image_factory=SvgPathImage,
                      box_size=10, border=1)
    buf = BytesIO()
    img.save(buf)
    return HttpResponse(buf.getvalue(), content_type='image/svg+xml')


def issue_map(request):
    return render(request, 'issues/issue_map.html', {
        'categories': Category.objects.filter(is_active=True), 'toles': Tole.objects.filter(ward=4),
        'statuses': PUBLIC_STATUSES,
    })


# ---------- JSON endpoints (read-only; REST-ready) ----------
def _issue_json(issue, request):
    pos = issue.map_position()
    return {
        'id': issue.pk, 'tracking_code': issue.tracking_code, 'title': issue.title, 'slug': issue.slug,
        'category': {'slug': issue.category.slug, 'name_ne': issue.category.name_ne,
                     'name_en': issue.category.name_en, 'color': issue.category.color,
                     'icon': issue.category.icon},
        'status': issue.status, 'lat': pos[0] if pos else None, 'lng': pos[1] if pos else None,
        'tole': issue.place_label('ne'), 'address': issue.address,
        'created_at': issue.created_at.isoformat(), 'url': issue.get_absolute_url(),
        'thumb': issue.cover.thumb_url if issue.cover else '',
    }


@require_GET
def api_map_data(request):
    # Issues without an exact point are placed at their tole's point (set in the admin); others are skipped.
    items = [_issue_json(i, request) for i in filter_public_issues(request.GET)[:500]]
    return JsonResponse({'results': [i for i in items if i['lat'] is not None]})


@require_GET
def api_issues(request):
    qs = filter_public_issues(request.GET).order_by(SORTS.get(request.GET.get('sort'), '-created_at'))
    page = Paginator(qs, 20).get_page(request.GET.get('page'))
    return JsonResponse({'count': page.paginator.count, 'page': page.number, 'pages': page.paginator.num_pages,
                         'results': [_issue_json(i, request) for i in page]})


@require_GET
def api_issue_detail(request, pk):
    issue = get_object_or_404(Issue.objects.public().select_related('category', 'tole'), pk=pk)
    data = _issue_json(issue, request)
    data.update({'description': issue.description, 'priority': issue.priority,
                 'households_affected': issue.households_affected,
                 'updates': [{'title': u.title, 'title_en': u.title_en, 'description': u.description,
                              'status': u.status, 'created_at': u.created_at.isoformat()}
                             for u in issue.updates.filter(is_public=True)]})
    return JsonResponse(data)


@require_GET
def api_categories(request):
    return JsonResponse({'results': list(Category.objects.filter(is_active=True)
                                         .values('slug', 'name_ne', 'name_en', 'icon', 'color'))})


@require_GET
def api_statistics(request):
    stats = public_stats()
    return JsonResponse(stats)


@require_GET
def api_duplicates(request):
    """Used by the report form: are there similar open issues near this spot?"""
    try:
        category = int(request.GET.get('category', ''))
    except ValueError:
        return JsonResponse({'results': []})
    try:
        lat, lng = float(request.GET.get('lat')), float(request.GET.get('lng'))
    except (TypeError, ValueError):
        lat = lng = None
    tole_id = request.GET.get('tole', '')
    found = services.find_duplicates(category, request.GET.get('title', ''), lat, lng,
                                     tole_id=int(tole_id) if tole_id.isdigit() else None,
                                     tole_text=request.GET.get('tole_text', ''))
    results = []
    for issue in found:
        results.append({'title': issue.title, 'status': issue.status,
                        'tole': issue.place_label('ne'),
                        'url': issue.get_absolute_url() if issue.is_publicly_visible else '',
                        'code': issue.tracking_code, 'public': issue.is_publicly_visible})
    return JsonResponse({'results': results})
