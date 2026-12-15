import secrets

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone


class Status(models.TextChoices):
    SUBMITTED = 'SUBMITTED', 'Submitted'
    NEEDS_INFO = 'NEEDS_INFO', 'Needs information'
    VERIFIED = 'VERIFIED', 'Verified'
    ACKNOWLEDGED = 'ACKNOWLEDGED', 'Acknowledged'
    IN_PROGRESS = 'IN_PROGRESS', 'In progress'
    RESOLVED = 'RESOLVED', 'Resolved'
    CLOSED = 'CLOSED', 'Closed'
    REJECTED = 'REJECTED', 'Rejected'
    DUPLICATE = 'DUPLICATE', 'Duplicate'


class Priority(models.TextChoices):
    LOW = 'LOW', 'Low'
    MEDIUM = 'MEDIUM', 'Medium'
    HIGH = 'HIGH', 'High'
    URGENT = 'URGENT', 'Urgent'


PUBLIC_STATUSES = [Status.VERIFIED, Status.ACKNOWLEDGED, Status.IN_PROGRESS, Status.RESOLVED, Status.CLOSED]
PENDING_STATUSES = [Status.SUBMITTED, Status.NEEDS_INFO]
ACTIVE_STATUSES = [Status.VERIFIED, Status.ACKNOWLEDGED, Status.IN_PROGRESS]
DONE_STATUSES = [Status.RESOLVED, Status.CLOSED]


class Category(models.Model):
    slug = models.SlugField(unique=True)
    name_ne = models.CharField(max_length=80)
    name_en = models.CharField(max_length=80)
    icon = models.CharField(max_length=40, default='ti-alert-circle', help_text='Tabler icon class, e.g. ti-road')
    color = models.CharField(max_length=7, default='#1E2A5A')
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'name_en']
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name_en


class Tole(models.Model):
    name_ne = models.CharField(max_length=80)
    name_en = models.CharField(max_length=80, blank=True)
    ward = models.PositiveSmallIntegerField(default=4)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)

    class Meta:
        ordering = ['ward', 'name_ne']

    def __str__(self):
        return f'{self.name_en or self.name_ne} (Ward {self.ward})'


class IssueQuerySet(models.QuerySet):
    def public(self):
        return self.filter(is_public=True, status__in=PUBLIC_STATUSES)

    def pending(self):
        return self.filter(status__in=PENDING_STATUSES)


class Issue(models.Model):
    tracking_code = models.CharField(max_length=20, unique=True, editable=False)
    title = models.CharField(max_length=160)
    slug = models.SlugField(max_length=120, unique=True, editable=False)
    description = models.TextField()
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='issues')
    status = models.CharField(max_length=14, choices=Status.choices, default=Status.SUBMITTED)
    priority = models.CharField(max_length=8, choices=Priority.choices, default=Priority.MEDIUM)

    province = models.CharField(max_length=60, default='बागमती प्रदेश')
    district = models.CharField(max_length=60, default='दोलखा')
    municipality = models.CharField(max_length=80, default='बैतेश्वर गाउँपालिका')
    ward = models.PositiveSmallIntegerField(default=4)
    tole = models.ForeignKey(Tole, null=True, blank=True, on_delete=models.SET_NULL, related_name='issues')
    tole_text = models.CharField(max_length=120, blank=True,
                                 help_text='Tole/place typed by the reporter when it is not in the list. '
                                           'Moderators can later set the proper Tole above.')
    address = models.CharField(max_length=200, blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    households_affected = models.PositiveIntegerField(null=True, blank=True)

    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                 on_delete=models.SET_NULL, related_name='reported_issues')
    reporter_name = models.CharField(max_length=120, blank=True)
    reporter_phone = models.CharField(max_length=20, blank=True)
    reporter_email = models.EmailField(blank=True)

    is_anonymous = models.BooleanField(default=False, help_text='Hide the reporter name publicly.')
    is_public = models.BooleanField(default=True, help_text='Untick to hide a verified issue from public pages.')
    is_verified = models.BooleanField(default=False, editable=False)
    is_demo = models.BooleanField(default=False, help_text='Sample data; shown with a demo label.')
    duplicate_of = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL,
                                     related_name='duplicates')
    staff_note = models.TextField(blank=True, help_text='Internal only, never shown publicly.')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    objects = IssueQuerySet.as_manager()

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['ward']),
            models.Index(fields=['created_at']),
            models.Index(fields=['latitude', 'longitude']),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(latitude__isnull=True) | (Q(latitude__gte=-90) & Q(latitude__lte=90)),
                name='issue_latitude_range'),
            models.CheckConstraint(
                condition=Q(longitude__isnull=True) | (Q(longitude__gte=-180) & Q(longitude__lte=180)),
                name='issue_longitude_range'),
        ]

    def __str__(self):
        return f'{self.tracking_code} · {self.title}'

    def save(self, *args, **kwargs):
        if not self.tracking_code:
            self.tracking_code = self._next_code()
        if not self.slug:
            self.slug = f'{self.category.slug}-problem-baiteshwor-4-{secrets.token_hex(3)}'
        super().save(*args, **kwargs)

    @staticmethod
    def _next_code():
        n = (Issue.objects.order_by('-id').values_list('id', flat=True).first() or 0) + 1
        while Issue.objects.filter(tracking_code=f'BJ-4-{n:04d}').exists():
            n += 1
        return f'BJ-4-{n:04d}'

    def get_absolute_url(self):
        return reverse('issues:detail', args=[self.slug])

    @property
    def is_publicly_visible(self):
        return self.is_public and self.status in PUBLIC_STATUSES

    @property
    def display_reporter(self):
        """Name shown publicly, or None when the reporter stays anonymous."""
        return None if self.is_anonymous or not self.reporter_name else self.reporter_name

    @property
    def cover(self):
        for m in self.media.all():
            if m.media_type == 'IMAGE' and m.stage != 'AFTER':
                return m
        for m in self.media.all():
            if m.media_type == 'IMAGE':
                return m
        return None

    @property
    def location_text(self):
        return ', '.join(p for p in [self.tole.name_ne if self.tole else self.tole_text, self.address] if p)

    def place_label(self, lang='ne'):
        """Tole name from the list, or whatever the reporter typed."""
        if self.tole:
            return (self.tole.name_en or self.tole.name_ne) if lang == 'en' else self.tole.name_ne
        return self.tole_text

    def map_position(self):
        """(lat, lng) for map markers: exact point if known, otherwise the tole's point with a tiny stable offset."""
        if self.latitude is not None and self.longitude is not None:
            return self.latitude, self.longitude
        if self.tole and self.tole.latitude is not None and self.tole.longitude is not None:
            n = (self.pk or 0) * 2654435761 % 1000 / 1000.0
            m = (self.pk or 0) * 40503 % 1000 / 1000.0
            return self.tole.latitude + (n - .5) * 0.0036, self.tole.longitude + (m - .5) * 0.0036
        return None


def media_upload_path(instance, filename):
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else 'bin'
    return f'issues/{timezone.now():%Y/%m}/{secrets.token_hex(8)}.{ext}'


class IssueMedia(models.Model):
    class Stage(models.TextChoices):
        BEFORE = 'BEFORE', 'Before'
        EVIDENCE = 'EVIDENCE', 'Evidence'
        AFTER = 'AFTER', 'After'

    class Kind(models.TextChoices):
        IMAGE = 'IMAGE', 'Image'
        VIDEO = 'VIDEO', 'Video'

    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name='media')
    update = models.ForeignKey('IssueUpdate', null=True, blank=True, on_delete=models.SET_NULL, related_name='media')
    file = models.FileField(upload_to=media_upload_path)
    thumbnail = models.ImageField(upload_to='thumbs/%Y/%m/', blank=True)
    media_type = models.CharField(max_length=5, choices=Kind.choices)
    stage = models.CharField(max_length=8, choices=Stage.choices, default=Stage.EVIDENCE)
    caption = models.CharField(max_length=200, blank=True)
    is_demo = models.BooleanField(default=False)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']

    def __str__(self):
        return f'{self.media_type} for {self.issue.tracking_code}'

    @property
    def is_image(self):
        return self.media_type == 'IMAGE'

    @property
    def thumb_url(self):
        if self.thumbnail:
            return self.thumbnail.url
        return self.file.url if self.is_image else ''


class IssueUpdate(models.Model):
    class Kind(models.TextChoices):
        STATUS = 'STATUS', 'Status change'
        UPDATE = 'UPDATE', 'Progress update'
        RESPONSE = 'RESPONSE', 'Representative response'
        INFO = 'INFO', 'Information request/answer'

    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name='updates')
    kind = models.CharField(max_length=9, choices=Kind.choices, default=Kind.STATUS)
    title = models.CharField(max_length=160)
    title_en = models.CharField(max_length=160, blank=True)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=14, choices=Status.choices, blank=True)
    is_public = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name='+')
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['created_at', 'id']

    def __str__(self):
        return f'{self.issue.tracking_code}: {self.title}'


class AuditLog(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                              on_delete=models.SET_NULL, related_name='audit_logs')
    action = models.CharField(max_length=60)
    issue = models.ForeignKey(Issue, null=True, blank=True, on_delete=models.SET_NULL, related_name='audit_logs')
    detail = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return f'{self.action} · {self.created_at:%Y-%m-%d %H:%M}'


class ModerationFlag(models.Model):
    class Reason(models.TextChoices):
        SPAM = 'SPAM', 'Spam'
        DUPLICATE = 'DUPLICATE', 'Duplicate'
        FALSE_INFO = 'FALSE_INFO', 'False information'
        PERSONAL_ATTACK = 'PERSONAL_ATTACK', 'Personal attack'
        PRIVACY = 'PRIVACY', 'Privacy violation'
        INAPPROPRIATE = 'INAPPROPRIATE', 'Inappropriate content'

    class FlagStatus(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        ACTIONED = 'ACTIONED', 'Action taken'
        DISMISSED = 'DISMISSED', 'Dismissed'

    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name='flags')
    reported_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    reason = models.CharField(max_length=16, choices=Reason.choices)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=FlagStatus.choices, default=FlagStatus.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name='+')

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_reason_display()} — {self.issue.tracking_code}'
