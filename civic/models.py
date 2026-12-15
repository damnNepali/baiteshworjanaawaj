"""Citizen services: hero video, emergency directory, jobs, training, budget transparency, public ideas.

Everything is managed in the Django admin. Private contact details (phone, email) entered by citizens
are never rendered on public pages.
"""
from decimal import Decimal

from django.db import models
from django.db.models import Sum
from django.urls import reverse
from django.utils import timezone

from .validators import validate_document, validate_poster, validate_video

DEFAULT_FACEBOOK_VIDEO = 'https://www.facebook.com/reel/1062026363531245/'


# ---------------------------------------------------------------- hero video
class HeroVideo(models.Model):
    """The drone shot that plays at the top of the home page.

    Upload the original MP4: it plays silently on loop, full screen. Facebook does not allow its videos to
    autoplay inside other websites, so without a file the hero shows the poster (or the aerial photo) with a
    slow camera drift, and the Facebook video opens in a player when the visitor taps "Watch"."""
    title = models.CharField(max_length=120, default='बैतेश्वर–४ ड्रोन दृश्य')
    video = models.FileField(upload_to='hero/', blank=True, validators=[validate_video],
                             help_text='MP4 or WEBM, ideally 1080p, under 40 MB, 20–60 seconds. No sound needed.')
    poster = models.ImageField(upload_to='hero/', blank=True, validators=[validate_poster],
                               help_text='Still image shown while the video loads (optional).')
    facebook_url = models.URLField(blank=True, default=DEFAULT_FACEBOOK_VIDEO,
                                   help_text='Opened by the "Watch the drone video" button. Use the full video/reel link, not a share/v/ link.')
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'Hero video (drone shot)'

    def __str__(self):
        return self.title

    @classmethod
    def current(cls):
        return cls.objects.filter(is_active=True).first()


# ---------------------------------------------------------------- emergency directory
class EmergencyContact(models.Model):
    class Kind(models.TextChoices):
        POLICE = 'POLICE', 'प्रहरी / Police'
        AMBULANCE = 'AMBULANCE', 'एम्बुलेन्स / Ambulance'
        HOSPITAL = 'HOSPITAL', 'अस्पताल / स्वास्थ्य / Hospital & health'
        FIRE = 'FIRE', 'दमकल / Fire brigade'
        DISASTER = 'DISASTER', 'विपद् व्यवस्थापन / Disaster'
        LEADER = 'LEADER', 'जनप्रतिनिधि / Elected officials'
        OFFICE = 'OFFICE', 'सरकारी कार्यालय / Government offices'
        UTILITY = 'UTILITY', 'बिजुली, खानेपानी / Utilities'
        HELPLINE = 'HELPLINE', 'हेल्पलाइन / Helplines'
        OTHER = 'OTHER', 'अन्य / Other'

    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.OTHER)
    name_ne = models.CharField('Name (Nepali)', max_length=160, help_text='e.g. जिल्ला प्रहरी कार्यालय, दोलखा')
    name_en = models.CharField('Name (English)', max_length=160, blank=True)
    person_ne = models.CharField('Person / post (Nepali)', max_length=160, blank=True,
                                 help_text='e.g. गाउँपालिका अध्यक्ष — नाम')
    person_en = models.CharField('Person / post (English)', max_length=160, blank=True)
    place_ne = models.CharField('Place (Nepali)', max_length=120, blank=True, help_text='e.g. चरिकोट, जिरी, बैतेश्वर–४')
    place_en = models.CharField('Place (English)', max_length=120, blank=True)
    phone = models.CharField(max_length=40, blank=True, help_text='Main number. Contacts without a number are hidden.')
    phone_alt = models.CharField('Second number', max_length=40, blank=True)
    is_24h = models.BooleanField('Available 24 hours', default=False)
    hours_ne = models.CharField('Hours (Nepali)', max_length=120, blank=True, help_text='e.g. आइतबार–शुक्रबार १०–५')
    is_national = models.BooleanField('National short code', default=False, help_text='e.g. 100, 101, 102')
    verified_on = models.DateField(blank=True, null=True, help_text='Date someone last called and confirmed the number.')
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'kind', 'name_ne']

    def __str__(self):
        return f'{self.name_ne} ({self.phone or "no number"})'

    @property
    def tel(self):
        return ''.join(ch for ch in self.phone if ch.isdigit() or ch == '+')

    @property
    def tel_alt(self):
        return ''.join(ch for ch in self.phone_alt if ch.isdigit() or ch == '+')


# ---------------------------------------------------------------- jobs
class JobPost(models.Model):
    class Kind(models.TextChoices):
        GOVT = 'GOVT', 'सरकारी जागिर / Government job'
        LOCAL = 'LOCAL', 'गाउँपालिका / वडा / Local government'
        PROGRAM = 'PROGRAM', 'सरकारी कार्यक्रम / Government programme'
        PRIVATE = 'PRIVATE', 'निजी / Private'
        NGO = 'NGO', 'संघसंस्था / NGO'
        PART_TIME = 'PART_TIME', 'पार्ट टाइम / Part-time'

    class Apply(models.TextChoices):
        HERE = 'HERE', 'Apply on this website'
        LINK = 'LINK', 'Apply on another website'
        IN_PERSON = 'IN_PERSON', 'Apply in person / by phone'

    title_ne = models.CharField(max_length=200)
    title_en = models.CharField(max_length=200, blank=True)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.LOCAL)
    organization = models.CharField(max_length=160)
    place = models.CharField(max_length=120, blank=True)
    description = models.TextField()
    requirements = models.TextField(blank=True, help_text='One requirement per line.')
    positions = models.PositiveSmallIntegerField(default=1)
    salary = models.CharField(max_length=80, blank=True, help_text='e.g. रु. २५,००० मासिक')
    deadline = models.DateField(null=True, blank=True)
    apply_mode = models.CharField(max_length=10, choices=Apply.choices, default=Apply.HERE)
    apply_url = models.URLField(blank=True)
    contact_info = models.CharField(max_length=160, blank=True, help_text='Public office phone / address for applicants.')
    source_note = models.CharField(max_length=200, blank=True, help_text='Where this notice came from (e.g. गोरखापत्र, पालिका सूचना).')
    is_active = models.BooleanField(default=True)
    is_demo = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title_en or self.title_ne

    def get_absolute_url(self):
        return reverse('civic:job_detail', args=[self.pk])

    @property
    def is_open(self):
        return self.is_active and (self.deadline is None or self.deadline >= timezone.localdate())

    @property
    def requirement_lines(self):
        return [line.strip(' -•') for line in self.requirements.splitlines() if line.strip()]


class JobApplication(models.Model):
    class Status(models.TextChoices):
        NEW = 'NEW', 'New'
        SHORTLISTED = 'SHORTLISTED', 'Shortlisted'
        CONTACTED = 'CONTACTED', 'Contacted'
        SELECTED = 'SELECTED', 'Selected'
        NOT_SELECTED = 'NOT_SELECTED', 'Not selected'

    job = models.ForeignKey(JobPost, on_delete=models.CASCADE, related_name='applications')
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    tole_text = models.CharField('Tole / place', max_length=120, blank=True)
    education = models.CharField(max_length=160, blank=True)
    experience = models.TextField(blank=True)
    cv = models.FileField('CV (optional)', upload_to='cv/%Y/', blank=True, validators=[validate_document])
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.NEW)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [models.UniqueConstraint(fields=['job', 'phone'], name='one_application_per_phone')]

    def __str__(self):
        return f'{self.name} → {self.job}'


# ---------------------------------------------------------------- training
class TrainingProgram(models.Model):
    class Track(models.TextChoices):
        AI = 'AI', 'AI (कृत्रिम बुद्धिमत्ता) / AI tools'
        CONTENT = 'CONTENT', 'कन्टेन्ट क्रिएसन / Content creation'
        VIDEO = 'VIDEO', 'भिडियो सम्पादन / Video editing'
        PHOTO = 'PHOTO', 'फोटो सम्पादन / Photo editing'
        TECH = 'TECH', 'प्राविधिक / Technical'
        NONTECH = 'NONTECH', 'गैर-प्राविधिक / Non-technical'

    class Mode(models.TextChoices):
        IN_PERSON = 'IN_PERSON', 'भौतिक कक्षा / In person'
        ONLINE = 'ONLINE', 'अनलाइन / Online'
        HYBRID = 'HYBRID', 'दुवै / Hybrid'

    track = models.CharField(max_length=10, choices=Track.choices)
    title_ne = models.CharField(max_length=160)
    title_en = models.CharField(max_length=160, blank=True)
    summary_ne = models.TextField()
    summary_en = models.TextField(blank=True)
    syllabus = models.TextField(blank=True, help_text='One topic per line.')
    duration_ne = models.CharField(max_length=80, blank=True, help_text='e.g. ६ हप्ता')
    duration_en = models.CharField(max_length=80, blank=True)
    schedule_ne = models.CharField(max_length=120, blank=True, help_text='e.g. बिहान ६–८ वा शनिबार')
    schedule_en = models.CharField(max_length=120, blank=True)
    mode = models.CharField(max_length=10, choices=Mode.choices, default=Mode.IN_PERSON)
    venue = models.CharField(max_length=160, blank=True)
    seats = models.PositiveSmallIntegerField(default=25)
    fee_ne = models.CharField(max_length=60, default='निःशुल्क')
    fee_en = models.CharField(max_length=60, default='Free')
    starts_on = models.DateField(null=True, blank=True)
    placement_note_ne = models.CharField(max_length=240, blank=True,
                                         help_text='Placement promise shown on the card. Only promise what you can keep.')
    placement_note_en = models.CharField(max_length=240, blank=True)
    is_open = models.BooleanField('Accepting applications', default=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return self.title_en or self.title_ne

    @property
    def syllabus_lines(self):
        return [line.strip(' -•') for line in self.syllabus.splitlines() if line.strip()]

    @property
    def seats_left(self):
        return max(self.seats - self.applications.exclude(status=TrainingApplication.Status.DECLINED).count(), 0)


class TrainingApplication(models.Model):
    class Level(models.TextChoices):
        SCHOOL = 'SCHOOL', 'विद्यालय (कक्षा ८–१२) / School'
        COLLEGE = 'COLLEGE', 'कलेज / College'
        GRADUATE = 'GRADUATE', 'अध्ययन सकिएको / Finished studies'
        OTHER = 'OTHER', 'अन्य / Other'

    class Time(models.TextChoices):
        MORNING = 'MORNING', 'बिहान / Morning'
        DAY = 'DAY', 'दिउँसो / Daytime'
        EVENING = 'EVENING', 'बेलुका / Evening'
        WEEKEND = 'WEEKEND', 'शनिबार / Weekend'

    class Device(models.TextChoices):
        LAPTOP = 'LAPTOP', 'ल्यापटप/कम्प्युटर छ / Laptop or computer'
        PHONE = 'PHONE', 'स्मार्टफोन मात्र / Smartphone only'
        NONE = 'NONE', 'केही छैन / None'

    class Status(models.TextChoices):
        NEW = 'NEW', 'New'
        ACCEPTED = 'ACCEPTED', 'Accepted'
        WAITLIST = 'WAITLIST', 'Waiting list'
        COMPLETED = 'COMPLETED', 'Completed training'
        PLACED = 'PLACED', 'Placed in a job'
        DECLINED = 'DECLINED', 'Declined'

    program = models.ForeignKey(TrainingProgram, on_delete=models.CASCADE, related_name='applications')
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    age = models.PositiveSmallIntegerField(null=True, blank=True)
    level = models.CharField('Study level', max_length=10, choices=Level.choices, default=Level.COLLEGE)
    institution = models.CharField('School / college', max_length=160, blank=True)
    tole_text = models.CharField('Tole / place', max_length=120, blank=True)
    preferred_time = models.CharField(max_length=10, choices=Time.choices, default=Time.MORNING)
    device = models.CharField(max_length=10, choices=Device.choices, default=Device.PHONE)
    goal = models.TextField('Why do you want to join?', blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.NEW)
    placed_at = models.CharField('Placed at (organisation)', max_length=160, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [models.UniqueConstraint(fields=['program', 'phone'], name='one_training_application_per_phone')]

    def __str__(self):
        return f'{self.name} → {self.program}'


# ---------------------------------------------------------------- budget transparency
class BudgetSource(models.Model):
    """Money that came in: a grant, a transfer or own revenue for one fiscal year."""

    class Level(models.TextChoices):
        FEDERAL = 'FEDERAL', 'संघीय सरकार / Federal'
        PROVINCE = 'PROVINCE', 'प्रदेश सरकार / Province'
        MUNICIPAL = 'MUNICIPAL', 'गाउँपालिका / Rural municipality'
        WARD = 'WARD', 'वडा कार्यालय / Ward'
        REVENUE = 'REVENUE', 'आन्तरिक आम्दानी / Own revenue'
        DONOR = 'DONOR', 'दाता / संघसंस्था / Donor'
        COMMUNITY = 'COMMUNITY', 'जनसहभागिता / Community'

    fiscal_year = models.CharField(max_length=12, help_text='e.g. 2082/83')
    level = models.CharField(max_length=10, choices=Level.choices)
    title_ne = models.CharField(max_length=200, help_text='e.g. वित्तीय समानीकरण अनुदान')
    title_en = models.CharField(max_length=200, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    received_on = models.DateField(null=True, blank=True)
    document = models.FileField(upload_to='budget/sources/', blank=True, validators=[validate_document],
                                help_text='Decision / letter (PDF or photo).')
    note = models.CharField(max_length=240, blank=True)
    is_demo = models.BooleanField(default=False)

    class Meta:
        ordering = ['-fiscal_year', 'level', 'id']

    def __str__(self):
        return f'{self.fiscal_year} · {self.title_ne} · {self.amount}'

    @property
    def allocated(self):
        return self.projects.aggregate(s=Sum('allocated_amount'))['s'] or Decimal('0')


class Project(models.Model):
    class Status(models.TextChoices):
        PLANNED = 'PLANNED', 'योजना स्वीकृत / Planned'
        TENDERING = 'TENDERING', 'टेन्डर प्रक्रियामा / Tendering'
        IN_PROGRESS = 'IN_PROGRESS', 'काम भइरहेको / In progress'
        COMPLETED = 'COMPLETED', 'काम सकिएको / Completed'
        HANDED_OVER = 'HANDED_OVER', 'हस्तान्तरण भएको / Handed over'
        STALLED = 'STALLED', 'रोकिएको / Stalled'

    class Method(models.TextChoices):
        TENDER = 'TENDER', 'खुला बोलपत्र (टेन्डर) / Open tender'
        QUOTATION = 'QUOTATION', 'सिलबन्दी दरभाउपत्र / Sealed quotation'
        USER_COMMITTEE = 'USER_COMMITTEE', 'उपभोक्ता समिति / User committee'
        DIRECT = 'DIRECT', 'अमानत / सोझै खरिद / Direct'

    fiscal_year = models.CharField(max_length=12)
    title_ne = models.CharField(max_length=200)
    title_en = models.CharField(max_length=200, blank=True)
    place = models.CharField('Tole / place', max_length=120, blank=True)
    sector = models.ForeignKey('issues.Category', null=True, blank=True, on_delete=models.SET_NULL, related_name='projects')
    description = models.TextField(blank=True)
    source = models.ForeignKey(BudgetSource, null=True, blank=True, on_delete=models.SET_NULL, related_name='projects')
    allocated_amount = models.DecimalField('Approved budget', max_digits=14, decimal_places=2)
    method = models.CharField('Procurement', max_length=16, choices=Method.choices, default=Method.TENDER)
    contractor = models.CharField('Contractor / user committee', max_length=200, blank=True,
                                  help_text='Who got the tender / contract.')
    contract_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    agreement_date = models.DateField('Contract signed on', null=True, blank=True)
    deadline = models.DateField('Completion deadline', null=True, blank=True)
    handover_date = models.DateField('Handed over on', null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PLANNED)
    progress = models.PositiveSmallIntegerField('Physical progress %', default=0)
    photo = models.ImageField(upload_to='budget/projects/', blank=True, validators=[validate_poster])
    is_public = models.BooleanField(default=True)
    is_demo = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-fiscal_year', 'title_ne']

    def __str__(self):
        return f'{self.fiscal_year} · {self.title_ne}'

    def get_absolute_url(self):
        return reverse('civic:project_detail', args=[self.pk])

    @property
    def spent(self):
        cached = getattr(self, '_spent', None)
        if cached is not None:
            return cached
        return self.expenses.aggregate(s=Sum('amount'))['s'] or Decimal('0')

    @property
    def remaining(self):
        return self.allocated_amount - self.spent

    @property
    def spent_pct(self):
        if not self.allocated_amount:
            return 0
        return min(int(self.spent * 100 / self.allocated_amount), 999)

    @property
    def is_over_budget(self):
        return self.spent > self.allocated_amount

    @property
    def is_overdue(self):
        return bool(self.deadline and self.deadline < timezone.localdate()
                    and self.status not in (self.Status.COMPLETED, self.Status.HANDED_OVER))

    @property
    def flags(self):
        """Automatic warnings shown publicly so citizens can ask questions."""
        out = []
        if self.is_over_budget:
            out.append('over_budget')
        if self.is_overdue:
            out.append('overdue')
        if self.status in (self.Status.COMPLETED, self.Status.HANDED_OVER) and self.progress < 100:
            out.append('progress_mismatch')
        if self.spent_pct >= 90 and self.progress < 50:
            out.append('spend_ahead')
        return out


class Expense(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='expenses')
    date = models.DateField()
    description = models.CharField(max_length=240)
    paid_to = models.CharField(max_length=160, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    document = models.FileField('Bill / voucher', upload_to='budget/expenses/', blank=True, validators=[validate_document])

    class Meta:
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.date} · {self.description} · {self.amount}'


class BudgetConcern(models.Model):
    """A citizen raising a question or complaint about a project or the budget."""

    class Kind(models.TextChoices):
        MISUSE = 'MISUSE', 'रकम दुरुपयोगको शंका / Suspected misuse'
        QUALITY = 'QUALITY', 'कामको गुणस्तर कमजोर / Poor quality'
        DELAY = 'DELAY', 'काम ढिलो / Delay'
        WRONG_INFO = 'WRONG_INFO', 'गलत विवरण / Wrong information'
        OTHER = 'OTHER', 'अन्य प्रश्न / Other question'

    class Status(models.TextChoices):
        NEW = 'NEW', 'नयाँ / New'
        REVIEWING = 'REVIEWING', 'छानबिन हुँदै / Being checked'
        ANSWERED = 'ANSWERED', 'जवाफ दिइएको / Answered'
        CLOSED = 'CLOSED', 'बन्द / Closed'

    project = models.ForeignKey(Project, null=True, blank=True, on_delete=models.SET_NULL, related_name='concerns')
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.OTHER)
    message = models.TextField()
    evidence = models.ImageField(upload_to='budget/concerns/', blank=True, validators=[validate_poster])
    name = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.NEW)
    response = models.TextField('Public response', blank=True,
                                help_text='When filled and the status is Answered, the question and this answer are shown publicly (without name or phone).')
    created_at = models.DateTimeField(auto_now_add=True)
    answered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_kind_display()} · {self.project or "general"}'

    def save(self, *args, **kwargs):
        if self.status == self.Status.ANSWERED and self.response and not self.answered_at:
            self.answered_at = timezone.now()
        super().save(*args, **kwargs)


# ---------------------------------------------------------------- public ideas board
class Idea(models.Model):
    """A public suggestion. Shown after a moderator publishes it; others can support it."""

    class Topic(models.TextChoices):
        DEVELOPMENT = 'DEVELOPMENT', 'पूर्वाधार / Infrastructure'
        EDUCATION = 'EDUCATION', 'शिक्षा / Education'
        HEALTH = 'HEALTH', 'स्वास्थ्य / Health'
        AGRICULTURE = 'AGRICULTURE', 'कृषि / Agriculture'
        YOUTH = 'YOUTH', 'युवा र रोजगारी / Youth & jobs'
        TOURISM = 'TOURISM', 'पर्यटन / Tourism'
        ENVIRONMENT = 'ENVIRONMENT', 'वातावरण / Environment'
        GOVERNANCE = 'GOVERNANCE', 'सुशासन / Good governance'
        OTHER = 'OTHER', 'अन्य / Other'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'समीक्षामा (सार्वजनिक छैन) / Pending'
        PUBLISHED = 'PUBLISHED', 'सार्वजनिक / Published'
        CONSIDERING = 'CONSIDERING', 'विचाराधीन / Under consideration'
        PLANNED = 'PLANNED', 'योजनामा राखिएको / Planned'
        DONE = 'DONE', 'लागू भयो / Done'
        DECLINED = 'DECLINED', 'सम्भव नभएको / Not possible'
        HIDDEN = 'HIDDEN', 'लुकाइएको / Hidden'

    PUBLIC = ('PUBLISHED', 'CONSIDERING', 'PLANNED', 'DONE', 'DECLINED')

    topic = models.CharField(max_length=12, choices=Topic.choices, default=Topic.OTHER)
    title = models.CharField(max_length=140)
    body = models.TextField()
    name = models.CharField(max_length=120, blank=True, help_text='Shown publicly unless empty.')
    tole_text = models.CharField('Tole / place', max_length=120, blank=True)
    phone = models.CharField(max_length=20, blank=True, help_text='Private.')
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    response = models.TextField('Team response (public)', blank=True)
    supporters = models.PositiveIntegerField(default=0)
    is_demo = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-supporters', '-created_at']

    def __str__(self):
        return self.title

    @property
    def is_public(self):
        return self.status in self.PUBLIC


class IdeaSupport(models.Model):
    idea = models.ForeignKey(Idea, on_delete=models.CASCADE, related_name='supports')
    voter = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['idea', 'voter'], name='one_support_per_voter')]
