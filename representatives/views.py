from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from core.i18n import get_lang, pick
from issues import services as issue_services
from issues.forms import ProgressUpdateForm
from issues.models import Category, Issue, Status, Tole
from issues.views import filter_public_issues

from . import services
from .forms import ResponseForm
from .models import Representative, RepresentativeResponse


def rep_required(view):
    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        rep = getattr(request.user, 'representative', None)
        if not rep or not rep.verified:
            raise PermissionDenied
        request.rep = rep
        return view(request, *args, **kwargs)
    return wrapper


def public_list(request):
    """Neutral directory: alphabetical only, no ranking or scores."""
    reps = Representative.objects.filter(verified=True).order_by('name')
    return render(request, 'representative/list.html', {'reps': reps})


@rep_required
def dashboard(request):
    rep = request.rep
    public = Issue.objects.public()
    return render(request, 'representative/dashboard.html', {
        'rep': rep,
        'awaiting': public.filter(status=Status.VERIFIED).exclude(responses__representative=rep).count(),
        'my_responses': rep.responses.count(),
        'in_progress': public.filter(status=Status.IN_PROGRESS).count(),
        'recent': public.filter(status__in=[Status.VERIFIED, Status.ACKNOWLEDGED])
                        .select_related('category', 'tole').order_by('-verified_at')[:6],
    })


@rep_required
def issues(request):
    qs = filter_public_issues(request.GET).order_by('-updated_at')
    page = Paginator(qs, 15).get_page(request.GET.get('page'))
    return render(request, 'representative/issues.html', {
        'page': page, 'categories': Category.objects.filter(is_active=True),
        'toles': Tole.objects.filter(ward=4), 'params': request.GET,
        'statuses': [Status.VERIFIED, Status.ACKNOWLEDGED, Status.IN_PROGRESS, Status.RESOLVED],
    })


@rep_required
def issue_work(request, pk):
    issue = get_object_or_404(Issue.objects.public().select_related('category', 'tole'), pk=pk)
    lang = get_lang(request)
    response_form, update_form = ResponseForm(), ProgressUpdateForm()
    if request.method == 'POST':
        if request.POST.get('form') == 'response':
            response_form = ResponseForm(request.POST)
            if response_form.is_valid():
                services.add_response(issue, request.rep, response_form)
                messages.success(request, pick(lang, 'प्रतिक्रिया प्रकाशित भयो।', 'Response published.'))
                return redirect('representatives:issue_work', pk=issue.pk)
        elif request.POST.get('form') == 'update':
            update_form = ProgressUpdateForm(request.POST, request.FILES)
            if update_form.is_valid():
                cd = update_form.cleaned_data
                try:
                    issue_services.add_progress_update(issue, request.user, cd['title'], cd['description'],
                                                       cd.get('media'), stage=cd['stage'],
                                                       new_status=cd.get('new_status') or None)
                    messages.success(request, pick(lang, 'अपडेट थपियो।', 'Update added.'))
                    return redirect('representatives:issue_work', pk=issue.pk)
                except ValidationError as exc:
                    update_form.add_error(None, exc.messages[0])
    return render(request, 'representative/issue_work.html', {
        'issue': issue, 'response_form': response_form, 'update_form': update_form,
        'responses': issue.responses.select_related('representative'),
        'updates': issue.updates.filter(is_public=True)[:8],
    })


@rep_required
def my_responses(request):
    items = request.rep.responses.select_related('issue', 'issue__category').order_by('-created_at')
    return render(request, 'representative/responses.html', {'items': items})


@rep_required
def edit_response(request, pk):
    response = get_object_or_404(RepresentativeResponse, pk=pk, representative=request.rep)
    form = ResponseForm(request.POST or None, instance=response)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, pick(get_lang(request), 'प्रतिक्रिया अद्यावधिक भयो।', 'Response updated.'))
        return redirect('representatives:responses')
    return render(request, 'representative/edit_response.html', {'form': form, 'response': response})
