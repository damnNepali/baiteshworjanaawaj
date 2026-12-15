"""Public debate: one topic, two sides, a poll, and arguments anyone can post without an account.

Visitors are recognised only by a hash of their browser session, so a person can change their poll vote,
like an argument once and delete what they wrote, without signing up. Arguments and comments appear at
once; anything reported by several people is hidden automatically until a moderator checks it in the admin.
"""
from django.db import models
from django.db.models import Count, Q
from django.urls import reverse

from civic.validators import validate_poster

AUTO_HIDE_REPORTS = 5


class Side(models.TextChoices):
    FOR = 'FOR', 'पक्षमा / For'
    AGAINST = 'AGAINST', 'विपक्षमा / Against'


class Topic(models.Model):
    slug = models.SlugField(unique=True, help_text='Short English web address, e.g. hanumanteshwor-campus-name')
    title = models.CharField(max_length=200)
    summary = models.TextField('Background (caption)', help_text='What happened, neutrally. Shown at the top.')
    question = models.CharField('Poll question', max_length=200)
    for_label = models.CharField('“For” side label', max_length=80, default='पक्षमा')
    against_label = models.CharField('“Against” side label', max_length=80, default='विपक्षमा')
    neutral_label = models.CharField('Undecided label', max_length=80, default='भन्न सक्दिनँ')
    points_for = models.TextField('Main points — for', blank=True, help_text='One point per line. Keep both sides fair.')
    points_against = models.TextField('Main points — against', blank=True, help_text='One point per line.')
    source_note = models.CharField(max_length=240, blank=True)
    image = models.ImageField(upload_to='debate/', blank=True, validators=[validate_poster])
    is_published = models.BooleanField(default=True)
    is_open = models.BooleanField('Open for votes and posts', default=True)
    is_pinned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_pinned', '-created_at']

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('debate:topic', args=[self.slug])

    def poll(self):
        c = self.votes.aggregate(
            f=Count('id', filter=Q(choice=Vote.Choice.FOR)),
            a=Count('id', filter=Q(choice=Vote.Choice.AGAINST)),
            n=Count('id', filter=Q(choice=Vote.Choice.NEUTRAL)))
        total = c['f'] + c['a'] + c['n']

        def pct(x):
            return round(x * 100 / total) if total else 0
        return {'for': c['f'], 'against': c['a'], 'neutral': c['n'], 'total': total,
                'for_pct': pct(c['f']), 'against_pct': pct(c['a']), 'neutral_pct': pct(c['n'])}

    @staticmethod
    def _lines(text):
        return [line.strip(' -•') for line in text.splitlines() if line.strip()]

    @property
    def points_for_lines(self):
        return self._lines(self.points_for)

    @property
    def points_against_lines(self):
        return self._lines(self.points_against)


class Vote(models.Model):
    class Choice(models.TextChoices):
        FOR = 'FOR', 'पक्षमा'
        AGAINST = 'AGAINST', 'विपक्षमा'
        NEUTRAL = 'NEUTRAL', 'भन्न सक्दिनँ'

    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='votes')
    voter = models.CharField(max_length=64)
    choice = models.CharField(max_length=8, choices=Choice.choices)
    ip_hash = models.CharField(max_length=16, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['topic', 'voter'], name='one_debate_vote_per_voter')]


class Argument(models.Model):
    class Role(models.TextChoices):
        ALUMNUS = 'ALUMNUS', 'पूर्वविद्यार्थी / Former student'
        STUDENT = 'STUDENT', 'विद्यार्थी / Student'
        PARENT = 'PARENT', 'अभिभावक / Parent'
        TEACHER = 'TEACHER', 'शिक्षक / Teacher'
        LOCAL = 'LOCAL', 'स्थानीय बासिन्दा / Local resident'
        OTHER = 'OTHER', 'अन्य / Other'

    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='arguments')
    side = models.CharField(max_length=8, choices=Side.choices)
    name = models.CharField(max_length=80, blank=True, help_text='Shown publicly unless empty.')
    role = models.CharField('I am a', max_length=8, choices=Role.choices, blank=True)
    body = models.TextField(max_length=4000)
    likes = models.PositiveIntegerField(default=0)
    reports = models.PositiveIntegerField(default=0)
    is_hidden = models.BooleanField(default=False, help_text='Hidden from the public page.')
    voter = models.CharField(max_length=64, editable=False)
    ip_hash = models.CharField(max_length=16, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-likes', '-created_at']

    def __str__(self):
        return f'{self.get_side_display()} · {self.body[:60]}'


class Comment(models.Model):
    argument = models.ForeignKey(Argument, on_delete=models.CASCADE, related_name='comments')
    name = models.CharField(max_length=80, blank=True)
    body = models.TextField(max_length=1500)
    reports = models.PositiveIntegerField(default=0)
    is_hidden = models.BooleanField(default=False)
    voter = models.CharField(max_length=64, editable=False)
    ip_hash = models.CharField(max_length=16, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return self.body[:60]


class Like(models.Model):
    argument = models.ForeignKey(Argument, on_delete=models.CASCADE, related_name='like_set')
    voter = models.CharField(max_length=64)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['argument', 'voter'], name='one_like_per_voter')]


class Report(models.Model):
    argument = models.ForeignKey(Argument, null=True, blank=True, on_delete=models.CASCADE, related_name='report_set')
    comment = models.ForeignKey(Comment, null=True, blank=True, on_delete=models.CASCADE, related_name='report_set')
    voter = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['argument', 'voter'], condition=Q(argument__isnull=False),
                                    name='one_report_per_argument'),
            models.UniqueConstraint(fields=['comment', 'voter'], condition=Q(comment__isnull=False),
                                    name='one_report_per_comment'),
        ]
