import hashlib

from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.db.models import Count, F, Prefetch, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.i18n import get_lang, pick
from core.ratelimit import client_ip, ratelimit

from .forms import ArgumentForm, CommentForm
from .models import AUTO_HIDE_REPORTS, Argument, Comment, Like, Report, Side, Topic, Vote


def _voter(request):
    if not request.session.session_key:
        request.session.save()
    return hashlib.sha256(f'debate:{request.session.session_key}'.encode()).hexdigest()


def _ip_hash(request):
    return hashlib.sha256(f'{settings.SECRET_KEY}:{client_ip(request)}'.encode()).hexdigest()[:16]


def _ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


def _say(request, ne, en, level=messages.SUCCESS):
    messages.add_message(request, level, pick(get_lang(request), ne, en))


def topic_list(request):
    topics = (Topic.objects.filter(is_published=True)
              .annotate(n_votes=Count('votes', distinct=True),
                        n_args=Count('arguments', filter=Q(arguments__is_hidden=False), distinct=True)))
    return render(request, 'debate/list.html', {'topics': topics})


def topic_detail(request, slug):
    topic = get_object_or_404(Topic, slug=slug, is_published=True)
    voter = _voter(request)
    form = ArgumentForm(request.POST or None)
    if request.method == 'POST':
        if not topic.is_open:
            return redirect(topic)
        if request.POST.get('website'):  # honeypot
            return redirect(topic)
        if _post_limited(request):
            _say(request, 'धेरै पटक लेख्नुभयो। केही समयपछि प्रयास गर्नुहोस्।', 'Too many posts. Try again later.',
                 messages.ERROR)
            return redirect(topic)
        if form.is_valid():
            arg = form.save(commit=False)
            arg.topic, arg.voter, arg.ip_hash = topic, voter, _ip_hash(request)
            arg.save()
            _say(request, 'तपाईंको विचार सार्वजनिक भयो। धन्यवाद!', 'Your view is published. Thank you!')
            return redirect(f'{topic.get_absolute_url()}#arg-{arg.pk}')

    sort = 'new' if request.GET.get('sort') == 'new' else 'top'
    order = ['-created_at'] if sort == 'new' else ['-likes', '-created_at']
    visible_comments = Prefetch('comments', queryset=Comment.objects.filter(is_hidden=False))
    args = list(topic.arguments.filter(is_hidden=False).order_by(*order).prefetch_related(visible_comments))
    liked = set(Like.objects.filter(voter=voter, argument__in=args).values_list('argument_id', flat=True))
    my_vote = Vote.objects.filter(topic=topic, voter=voter).values_list('choice', flat=True).first()
    bad_side = form.data.get('side') if form.errors else ''
    poll = topic.poll()
    args_for = [a for a in args if a.side == Side.FOR]
    args_against = [a for a in args if a.side == Side.AGAINST]
    return render(request, 'debate/topic.html', {
        'topic': topic, 'poll': poll, 'my_vote': my_vote, 'sort': sort, 'voter': voter,
        'poll_rows': [
            (Vote.Choice.FOR, topic.for_label, poll['for'], poll['for_pct'], 'for'),
            (Vote.Choice.AGAINST, topic.against_label, poll['against'], poll['against_pct'], 'against'),
            (Vote.Choice.NEUTRAL, topic.neutral_label, poll['neutral'], poll['neutral_pct'], 'neutral'),
        ],
        'sides': [(Side.FOR, topic.for_label, 'for', args_for),
                  (Side.AGAINST, topic.against_label, 'against', args_against)],
        'args_for': args_for, 'args_against': args_against,
        'liked': liked, 'form': form, 'error_side': bad_side, 'comment_form': CommentForm(),
        'share_url': request.build_absolute_uri(topic.get_absolute_url()),
    })


def _post_limited(request, limit=15, period=3600):
    """Same idea as core.ratelimit, used inside topic_detail because GETs on that view must never be limited."""
    key = f'rl:debate_post:{client_ip(request)}'
    cache.add(key, 0, period)
    try:
        return cache.incr(key) > limit
    except ValueError:
        cache.set(key, 1, period)
        return False


@require_POST
@ratelimit('debate_vote', 60, 3600)
def vote(request, slug):
    topic = get_object_or_404(Topic, slug=slug, is_published=True)
    choice = request.POST.get('choice', '')
    if not topic.is_open or choice not in Vote.Choice.values:
        if _ajax(request):
            return JsonResponse({'ok': False}, status=400)
        return redirect(topic)
    voter = _voter(request)
    Vote.objects.update_or_create(topic=topic, voter=voter,
                                  defaults={'choice': choice, 'ip_hash': _ip_hash(request)})
    if _ajax(request):
        return JsonResponse({'ok': True, 'mine': choice, 'poll': topic.poll()})
    _say(request, 'तपाईंको मत दर्ता भयो। चाहेमा जुनसुकै बेला परिवर्तन गर्न सक्नुहुन्छ।',
         'Your vote is saved. You can change it any time.')
    return redirect(f'{topic.get_absolute_url()}#poll')


@require_POST
@ratelimit('debate_like', 200, 3600)
def like(request, pk):
    arg = get_object_or_404(Argument, pk=pk, is_hidden=False, topic__is_published=True)
    voter = _voter(request)
    deleted, _ = Like.objects.filter(argument=arg, voter=voter).delete()
    liked = False
    if deleted:
        Argument.objects.filter(pk=pk, likes__gt=0).update(likes=F('likes') - 1)
    else:
        try:
            with transaction.atomic():
                Like.objects.create(argument=arg, voter=voter)
                Argument.objects.filter(pk=pk).update(likes=F('likes') + 1)
            liked = True
        except IntegrityError:
            liked = True
    arg.refresh_from_db(fields=['likes'])
    if _ajax(request):
        return JsonResponse({'ok': True, 'liked': liked, 'likes': arg.likes})
    return redirect(f'{arg.topic.get_absolute_url()}#arg-{arg.pk}')


@require_POST
@ratelimit('debate_comment', 40, 3600)
def comment(request, pk):
    arg = get_object_or_404(Argument, pk=pk, is_hidden=False, topic__is_published=True)
    if request.POST.get('website') or not arg.topic.is_open:
        return redirect(arg.topic)
    form = CommentForm(request.POST)
    if form.is_valid():
        c = form.save(commit=False)
        c.argument, c.voter, c.ip_hash = arg, _voter(request), _ip_hash(request)
        c.save()
    else:
        _say(request, 'प्रतिक्रिया खाली छ वा धेरै लामो छ।', 'The comment is empty or too long.', messages.ERROR)
    return redirect(f'{arg.topic.get_absolute_url()}#arg-{arg.pk}')


def _target(kind, pk):
    if kind == 'arg':
        return get_object_or_404(Argument, pk=pk)
    if kind == 'comment':
        return get_object_or_404(Comment, pk=pk)
    raise Http404


def _topic_of(obj):
    return obj.topic if isinstance(obj, Argument) else obj.argument.topic


@require_POST
@ratelimit('debate_report', 30, 3600)
def report(request, kind, pk):
    obj = _target(kind, pk)
    field = 'argument' if kind == 'arg' else 'comment'
    try:
        with transaction.atomic():
            Report.objects.create(voter=_voter(request), **{field: obj})
            type(obj).objects.filter(pk=pk).update(reports=F('reports') + 1)
            obj.refresh_from_db(fields=['reports'])
            if obj.reports >= AUTO_HIDE_REPORTS:
                type(obj).objects.filter(pk=pk).update(is_hidden=True)
    except IntegrityError:
        pass
    _say(request, 'रिपोर्ट गर्नुभएकोमा धन्यवाद। मोडरेटरले हेर्नेछन्।', 'Thanks — a moderator will check it.')
    return redirect(_topic_of(obj))


@require_POST
def delete(request, kind, pk):
    obj = _target(kind, pk)
    topic = _topic_of(obj)
    if obj.voter == _voter(request):
        obj.delete()
        _say(request, 'मेटाइयो।', 'Deleted.')
    return redirect(topic)
