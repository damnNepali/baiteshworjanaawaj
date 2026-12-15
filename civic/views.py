import hashlib
from decimal import Decimal

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import DecimalField, F, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.i18n import get_lang, pick
from core.ratelimit import ratelimit

from .forms import BudgetConcernForm, IdeaForm, JobApplicationForm, TrainingApplicationForm
from .models import (BudgetConcern, BudgetSource, EmergencyContact, Expense, Idea, IdeaSupport, JobPost, Project,
                     TrainingProgram)

ZERO = Value(Decimal('0'), output_field=DecimalField(max_digits=14, decimal_places=2))


def _thanks(request, ne, en):
    messages.success(request, pick(get_lang(request), ne, en))


def _honeypot(request):
    return request.method == 'POST' and bool(request.POST.get('website'))


# ---------------------------------------------------------------- emergency
def emergency(request):
    contacts = EmergencyContact.objects.filter(is_active=True).exclude(phone='')
    groups = []
    for value, label in EmergencyContact.Kind.choices:
        items = [c for c in contacts if c.kind == value]
        if items:
            ne, _, en = label.partition(' / ')
            groups.append({'kind': value, 'ne': ne, 'en': en, 'items': items})
    return render(request, 'civic/emergency.html', {
        'groups': groups, 'national': [c for c in contacts if c.is_national], 'total': len(contacts)})


# ---------------------------------------------------------------- jobs
def jobs(request):
    kind = request.GET.get('kind', '')
    show = request.GET.get('show', 'open')
    qs = JobPost.objects.filter(is_active=True)
    if kind in JobPost.Kind.values:
        qs = qs.filter(kind=kind)
    if show != 'all':
        qs = qs.filter(Q(deadline__isnull=True) | Q(deadline__gte=timezone.localdate()))
    page = Paginator(qs, 12).get_page(request.GET.get('page'))
    return render(request, 'civic/jobs.html', {'page': page, 'kind': kind, 'show': show, 'kinds': JobPost.Kind.choices})


@ratelimit('job_apply', 6, 3600)
def job_detail(request, pk):
    job = get_object_or_404(JobPost, pk=pk, is_active=True)
    form = None
    if job.apply_mode == JobPost.Apply.HERE and job.is_open:
        form = JobApplicationForm(request.POST or None, request.FILES or None, job=job)
        if _honeypot(request):
            return redirect(job)
        if request.method == 'POST' and form.is_valid():
            application = form.save(commit=False)
            application.job = job
            try:
                with transaction.atomic():
                    application.save()
            except IntegrityError:
                form.add_error('phone', 'यो नम्बरबाट पहिले नै आवेदन परिसकेको छ। / You have already applied with this number.')
            else:
                _thanks(request, 'तपाईंको आवेदन प्राप्त भयो। छनोट भएमा फोनबाट सम्पर्क गरिनेछ।',
                        'Your application was received. You will be called if shortlisted.')
                return redirect(job.get_absolute_url() + '#apply')
    return render(request, 'civic/job_detail.html', {'job': job, 'form': form})


# ---------------------------------------------------------------- training
def training(request):
    programs = TrainingProgram.objects.all()
    return render(request, 'civic/training.html', {'programs': programs, 'tracks': TrainingProgram.Track.choices})


@ratelimit('training_apply', 6, 3600)
def training_detail(request, pk):
    program = get_object_or_404(TrainingProgram, pk=pk)
    form = None
    if program.is_open:
        form = TrainingApplicationForm(request.POST or None, program=program)
        if _honeypot(request):
            return redirect('civic:training_detail', pk=pk)
        if request.method == 'POST' and form.is_valid():
            application = form.save(commit=False)
            application.program = program
            try:
                with transaction.atomic():
                    application.save()
            except IntegrityError:
                form.add_error('phone', 'यो नम्बरबाट पहिले नै आवेदन परिसकेको छ। / You have already applied with this number.')
            else:
                _thanks(request, 'तालिमका लागि तपाईंको नाम दर्ता भयो। कक्षा सुरु हुनु अघि फोन गरिनेछ।',
                        'You are registered for the training. We will call you before classes start.')
                return redirect(request.path + '#apply')
    others = TrainingProgram.objects.exclude(pk=pk).filter(is_open=True)[:3]
    return render(request, 'civic/training_detail.html', {'program': program, 'form': form, 'others': others})


# ---------------------------------------------------------------- budget transparency
def _projects():
    return (Project.objects.filter(is_public=True).select_related('source', 'sector')
            .annotate(_spent=Coalesce(Sum('expenses__amount'), ZERO)))


@ratelimit('concern', 6, 3600)
def budget(request):
    years = sorted(set(BudgetSource.objects.values_list('fiscal_year', flat=True))
                   | set(Project.objects.filter(is_public=True).values_list('fiscal_year', flat=True)), reverse=True)
    year = request.GET.get('year') or (years[0] if years else '')
    status = request.GET.get('status', '')
    sources = BudgetSource.objects.filter(fiscal_year=year)
    projects = _projects().filter(fiscal_year=year)
    if status in Project.Status.values:
        projects = projects.filter(status=status)
    if request.GET.get('flag') == '1':
        projects = [p for p in projects if p.flags]

    all_projects = list(_projects().filter(fiscal_year=year))
    received = sources.aggregate(s=Sum('amount'))['s'] or Decimal('0')
    allocated = sum((p.allocated_amount for p in all_projects), Decimal('0'))
    spent = sum((p.spent for p in all_projects), Decimal('0'))
    by_level = []
    for value, label in BudgetSource.Level.choices:
        amount = sources.filter(level=value).aggregate(s=Sum('amount'))['s']
        if amount:
            ne, _, en = label.partition(' / ')
            by_level.append({'ne': ne, 'en': en, 'amount': amount,
                             'pct': int(amount * 100 / received) if received else 0})

    form = BudgetConcernForm(request.POST or None, request.FILES or None)
    if _honeypot(request):
        return redirect('civic:budget')
    if request.method == 'POST' and form.is_valid():
        form.save()
        _thanks(request, 'तपाईंको प्रश्न/उजुरी प्राप्त भयो। छानबिन गरी जवाफ सार्वजनिक गरिनेछ।',
                'Your question was received. It will be checked and the answer published.')
        return redirect(request.path + '#raise')

    answered = (BudgetConcern.objects.filter(status=BudgetConcern.Status.ANSWERED).exclude(response='')
                .select_related('project')[:6])
    return render(request, 'civic/budget.html', {
        'years': years, 'year': year, 'status': status, 'statuses': Project.Status.choices,
        'flag_only': request.GET.get('flag') == '1',
        'sources': sources, 'projects': projects, 'by_level': by_level,
        'totals': {'received': received, 'allocated': allocated, 'spent': spent,
                   'unallocated': received - allocated, 'remaining': allocated - spent,
                   'spent_pct': int(spent * 100 / allocated) if allocated else 0,
                   'projects': len(all_projects), 'flagged': sum(1 for p in all_projects if p.flags),
                   'open_concerns': BudgetConcern.objects.exclude(status=BudgetConcern.Status.CLOSED).count()},
        'answered': answered, 'form': form,
    })


@ratelimit('concern', 6, 3600)
def project_detail(request, pk):
    project = get_object_or_404(_projects(), pk=pk)
    form = BudgetConcernForm(request.POST or None, request.FILES or None)
    if _honeypot(request):
        return redirect(project)
    if request.method == 'POST' and form.is_valid():
        concern = form.save(commit=False)
        concern.project = project
        concern.save()
        _thanks(request, 'तपाईंको प्रश्न/उजुरी प्राप्त भयो। छानबिन गरी जवाफ सार्वजनिक गरिनेछ।',
                'Your question was received. It will be checked and the answer published.')
        return redirect(project.get_absolute_url() + '#raise')
    return render(request, 'civic/project_detail.html', {
        'project': project, 'expenses': project.expenses.all(), 'form': form,
        'answered': project.concerns.filter(status=BudgetConcern.Status.ANSWERED).exclude(response=''),
        'concern_count': project.concerns.count(),
    })


# ---------------------------------------------------------------- ideas board
def _voter(request):
    if not request.session.session_key:
        request.session.save()
    return hashlib.sha256(f'idea:{request.session.session_key}'.encode()).hexdigest()


@ratelimit('idea', 5, 3600)
def ideas(request):
    topic = request.GET.get('topic', '')
    sort = request.GET.get('sort', 'top')
    qs = Idea.objects.filter(status__in=Idea.PUBLIC)
    if topic in Idea.Topic.values:
        qs = qs.filter(topic=topic)
    qs = qs.order_by('-created_at') if sort == 'new' else qs.order_by('-supporters', '-created_at')
    form = IdeaForm(request.POST or None)
    if _honeypot(request):
        return redirect('civic:ideas')
    if request.method == 'POST' and form.is_valid():
        form.save()
        _thanks(request, 'धन्यवाद! तपाईंको सुझाव समीक्षापछि सार्वजनिक हुनेछ।',
                'Thank you! Your idea will appear after a quick review.')
        return redirect(request.path + '#new-idea')
    page = Paginator(qs, 12).get_page(request.GET.get('page'))
    supported = set()
    if request.session.session_key:
        supported = set(IdeaSupport.objects.filter(voter=_voter(request), idea__in=list(page.object_list))
                        .values_list('idea_id', flat=True))
    return render(request, 'civic/ideas.html', {
        'page': page, 'form': form, 'topic': topic, 'sort': sort, 'topics': Idea.Topic.choices,
        'supported': supported})


@require_POST
@ratelimit('idea_support', 40, 3600)
def idea_support(request, pk):
    idea = get_object_or_404(Idea, pk=pk, status__in=Idea.PUBLIC)
    try:
        with transaction.atomic():
            IdeaSupport.objects.create(idea=idea, voter=_voter(request))
            Idea.objects.filter(pk=pk).update(supporters=F('supporters') + 1)
    except IntegrityError:
        pass  # already supported
    return redirect(request.POST.get('next') if str(request.POST.get('next', '')).startswith('/ideas/') else 'civic:ideas')
