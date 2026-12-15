from django.contrib import messages
from django.core.paginator import Paginator
from django.core.exceptions import PermissionDenied
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.i18n import get_lang, pick
from core.ratelimit import ratelimit

from .defaults import get_candidate
from .forms import SuggestionForm
from .models import Suggestion


@ratelimit('suggest', 8, 3600)
def profile(request):
    candidate = get_candidate()
    if candidate is None:
        return redirect('core:home')
    form = SuggestionForm(request.POST or None)
    if request.method == 'POST':
        if request.POST.get('website'):  # honeypot
            return redirect('candidate:profile')
        if form.is_valid():
            suggestion = form.save(commit=False)
            suggestion.candidate = candidate
            suggestion.save()
            messages.success(request, pick(get_lang(request),
                                           'तपाईंको सन्देश प्राप्त भयो। सुझावका लागि धन्यवाद!',
                                           'Your message was received. Thank you for your input!'))
            return redirect(request.path + '#suggest')
    return render(request, 'candidate/profile.html', {
        'candidate': candidate, 'form': form,
        'highlights': candidate.highlights.all(), 'milestones': candidate.milestones.all(),
        'vision_paragraphs': [p.strip() for p in (candidate.vision_en if get_lang(request) == 'en' and candidate.vision_en
                                                  else candidate.vision_ne).split('\n\n') if p.strip()],
    })


def _staff(request):
    if not request.user.is_authenticated:
        return redirect(f'/accounts/login/?next={request.path}')
    if not request.user.is_staff:
        raise PermissionDenied
    return None


def staff_suggestions(request):
    denied = _staff(request)
    if denied:
        return denied
    show = request.GET.get('show', 'new')
    qs = Suggestion.objects.all()
    if show == 'new':
        qs = qs.filter(is_handled=False)
    page = Paginator(qs, 20).get_page(request.GET.get('page'))
    return render(request, 'candidate/staff_suggestions.html', {'page': page, 'show': show})


@require_POST
def staff_suggestion_toggle(request, pk):
    denied = _staff(request)
    if denied:
        return denied
    item = get_object_or_404(Suggestion, pk=pk)
    item.is_handled = not item.is_handled
    item.save(update_fields=['is_handled'])
    return redirect(request.META.get('HTTP_REFERER') or 'candidate:staff_suggestions')
