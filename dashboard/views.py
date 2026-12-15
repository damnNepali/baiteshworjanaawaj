from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.i18n import get_lang, pick
from issues import services
from issues.forms import ReviewForm
from issues.models import (ACTIVE_STATUSES, AuditLog, DONE_STATUSES, Issue, ModerationFlag, PENDING_STATUSES,
                           Status)
from issues.views import owner_issue_response


def staff_required(view):
    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


# ---------- citizen ----------
@login_required
def home(request):
    mine = Issue.objects.filter(reporter=request.user)
    counts = {
        'total': mine.count(),
        'verified': mine.filter(is_verified=True).exclude(status__in=DONE_STATUSES).count(),
        'in_progress': mine.filter(status=Status.IN_PROGRESS).count(),
        'resolved': mine.filter(status__in=DONE_STATUSES).count(),
    }
    return render(request, 'dashboard/dashboard.html', {
        'counts': counts,
        'recent': mine.select_related('category', 'tole')[:5],
        'notes': request.user.notifications.all()[:6],
    })


@login_required
def my_reports(request):
    qs = Issue.objects.filter(reporter=request.user).select_related('category', 'tole')
    if request.GET.get('status'):
        qs = qs.filter(status=request.GET['status'])
    page = Paginator(qs, 10).get_page(request.GET.get('page'))
    return render(request, 'dashboard/my_reports.html', {'page': page, 'statuses': Status.values,
                                                         'current': request.GET.get('status', '')})


@login_required
def my_report(request, pk):
    issue = get_object_or_404(Issue.objects.select_related('category', 'tole'), pk=pk, reporter=request.user)
    return owner_issue_response(request, issue)


@login_required
def notifications(request):
    if request.method == 'POST':
        request.user.notifications.filter(is_read=False).update(is_read=True)
        return redirect('dashboard:notifications')
    page = Paginator(request.user.notifications.all(), 15).get_page(request.GET.get('page'))
    return render(request, 'dashboard/notifications.html', {'page': page})


# ---------- staff / moderators ----------
@staff_required
def staff_home(request):
    issues = Issue.objects.all()
    by_status = {r['status']: r['n'] for r in issues.values('status').annotate(n=Count('id'))}
    cards = {
        'total': issues.count(),
        'pending': sum(by_status.get(s, 0) for s in PENDING_STATUSES),
        'verified': by_status.get(Status.VERIFIED, 0) + by_status.get(Status.ACKNOWLEDGED, 0),
        'in_progress': by_status.get(Status.IN_PROGRESS, 0),
        'resolved': by_status.get(Status.RESOLVED, 0) + by_status.get(Status.CLOSED, 0),
        'open_flags': ModerationFlag.objects.filter(status='OPEN').count(),
    }
    monthly = list(issues.annotate(m=TruncMonth('created_at')).values('m').annotate(n=Count('id')).order_by('m'))[-12:]
    chart = {
        'status': {'labels_ne': [], 'labels_en': [], 'values': []},
        'monthly': {'labels': [m['m'].strftime('%Y-%m') for m in monthly], 'values': [m['n'] for m in monthly]},
    }
    from core.i18n import STATUS_META
    for code, n in by_status.items():
        chart['status']['labels_ne'].append(STATUS_META[code][0])
        chart['status']['labels_en'].append(STATUS_META[code][1])
        chart['status']['values'].append(n)
    pending = issues.filter(status__in=PENDING_STATUSES).select_related('category', 'tole').order_by('created_at')[:8]
    return render(request, 'dashboard/staff_dashboard.html', {'cards': cards, 'pending': pending, 'chart': chart})


@staff_required
def staff_queue(request):
    status = request.GET.get('status', 'pending')
    qs = Issue.objects.select_related('category', 'tole')
    if status == 'pending':
        qs = qs.filter(status__in=PENDING_STATUSES).order_by('created_at')
    elif status in Status.values:
        qs = qs.filter(status=status)
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(tracking_code__icontains=q) | Q(reporter_name__icontains=q))
    page = Paginator(qs, 15).get_page(request.GET.get('page'))
    return render(request, 'dashboard/staff_queue.html', {'page': page, 'status': status, 'q': q,
                                                          'statuses': Status.values})


@staff_required
def staff_review(request, pk):
    issue = get_object_or_404(Issue.objects.select_related('category', 'tole', 'reporter', 'duplicate_of'), pk=pk)
    lang = get_lang(request)
    form = ReviewForm(initial={'priority': issue.priority, 'status': issue.status})
    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            cd, action = form.cleaned_data, form.cleaned_data['action']
            try:
                if action == 'verify':
                    services.change_status(issue, Status.VERIFIED, request.user, note=cd['message'],
                                           priority=cd['priority'] or None)
                    messages.success(request, pick(lang, 'समस्या प्रमाणित र प्रकाशित भयो।', 'Issue verified and published.'))
                elif action == 'needs_info':
                    services.change_status(issue, Status.NEEDS_INFO, request.user, note=cd['message'])
                    messages.info(request, pick(lang, 'थप जानकारी मागियो।', 'Information requested.'))
                elif action == 'reject':
                    services.change_status(issue, Status.REJECTED, request.user, note=cd['message'])
                    messages.warning(request, pick(lang, 'समस्या अस्वीकृत भयो।', 'Issue rejected.'))
                elif action == 'duplicate':
                    if cd['original'].pk == issue.pk:
                        raise ValidationError('An issue cannot duplicate itself.')
                    services.merge_duplicate(issue, cd['original'], request.user)
                    messages.info(request, pick(lang, 'दोहोरिएको भनी मिलाइयो।', 'Merged as duplicate.'))
                elif action == 'priority':
                    issue.priority = cd['priority']
                    issue.save(update_fields=['priority', 'updated_at'])
                    services._audit(request.user, 'priority.changed', issue, cd['priority'])
                    messages.success(request, pick(lang, 'प्राथमिकता परिवर्तन भयो।', 'Priority updated.'))
                elif action == 'status':
                    services.change_status(issue, cd['status'], request.user, note=cd['message'])
                    messages.success(request, pick(lang, 'स्थिति परिवर्तन भयो।', 'Status updated.'))
                elif action == 'note':
                    issue.staff_note = cd['message']
                    issue.save(update_fields=['staff_note', 'updated_at'])
                    services._audit(request.user, 'note.saved', issue)
                    messages.success(request, pick(lang, 'नोट सुरक्षित भयो।', 'Note saved.'))
                return redirect('dashboard:staff_review', pk=issue.pk)
            except ValidationError as exc:
                messages.error(request, exc.messages[0])
    duplicates = services.find_duplicates(issue.category_id, issue.title, issue.latitude, issue.longitude, limit=4)
    return render(request, 'dashboard/staff_review.html', {
        'issue': issue, 'form': form, 'media': issue.media.all(),
        'updates': issue.updates.all(), 'duplicates': [d for d in duplicates if d.pk != issue.pk],
        'flags': issue.flags.all(), 'audit': issue.audit_logs.select_related('actor')[:12],
    })


@staff_required
def staff_flags(request):
    status = request.GET.get('status', 'OPEN')
    flags = ModerationFlag.objects.select_related('issue', 'reported_by')
    if status in ('OPEN', 'ACTIONED', 'DISMISSED'):
        flags = flags.filter(status=status)
    return render(request, 'dashboard/staff_flags.html', {'flags': flags[:60], 'status': status})


@staff_required
@require_POST
def staff_flag_resolve(request, pk):
    flag = get_object_or_404(ModerationFlag, pk=pk)
    outcome = request.POST.get('outcome')
    if outcome in ('ACTIONED', 'DISMISSED'):
        flag.status, flag.resolved_at, flag.resolved_by = outcome, timezone.now(), request.user
        flag.save()
        services._audit(request.user, f'flag.{outcome.lower()}', flag.issue, flag.get_reason_display())
        if outcome == 'ACTIONED' and request.POST.get('hide') == '1':
            flag.issue.is_public = False
            flag.issue.save(update_fields=['is_public', 'updated_at'])
    return redirect('dashboard:staff_flags')


@staff_required
def staff_audit(request):
    page = Paginator(AuditLog.objects.select_related('actor', 'issue'), 30).get_page(request.GET.get('page'))
    return render(request, 'dashboard/staff_audit.html', {'page': page})


@staff_required
def staff_card(request, pk):
    issue = get_object_or_404(Issue.objects.public().select_related('category', 'tole'), pk=pk)
    return render(request, 'dashboard/issue_card.html', {
        'issue': issue, 'page_url': request.build_absolute_uri(issue.get_absolute_url())})
