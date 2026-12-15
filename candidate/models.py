from django.db import models


class Candidate(models.Model):
    """The person this initiative is run by. Everything is editable in the admin."""
    name_ne = models.CharField(max_length=120)
    name_en = models.CharField(max_length=120, blank=True)
    position_ne = models.CharField(max_length=200, blank=True)
    position_en = models.CharField(max_length=200, blank=True)
    party_ne = models.CharField(max_length=120, blank=True)
    party_en = models.CharField(max_length=120, blank=True)
    tagline_ne = models.CharField(max_length=240, blank=True)
    tagline_en = models.CharField(max_length=240, blank=True)
    intro_ne = models.TextField(blank=True)
    intro_en = models.TextField(blank=True)
    vision_ne = models.TextField(blank=True, help_text='Shown as "आजको सोच / Vision". Blank lines make paragraphs.')
    vision_en = models.TextField(blank=True)
    photo = models.ImageField(upload_to='candidate/', blank=True, help_text='Optional. A default photo is used when empty.')
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.name_en or self.name_ne


class Highlight(models.Model):
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name='highlights')
    number_ne = models.CharField(max_length=20)
    number_en = models.CharField(max_length=20, blank=True)
    label_ne = models.CharField(max_length=120)
    label_en = models.CharField(max_length=120, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f'{self.number_en or self.number_ne} {self.label_en or self.label_ne}'


class Milestone(models.Model):
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name='milestones')
    label_ne = models.CharField(max_length=60, help_text='Short tag, e.g. बाल्यकाल')
    label_en = models.CharField(max_length=60, blank=True)
    title_ne = models.CharField(max_length=160)
    title_en = models.CharField(max_length=160, blank=True)
    text_ne = models.TextField()
    text_en = models.TextField(blank=True)
    icon = models.CharField(max_length=40, default='ti-point', help_text='Tabler icon class, e.g. ti-school')
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return self.title_en or self.title_ne


class Suggestion(models.Model):
    """Feedback / advice / suggestions / support messages sent to the candidate. Never shown publicly."""

    class Kind(models.TextChoices):
        SUGGESTION = 'SUGGESTION', 'Suggestion'
        FEEDBACK = 'FEEDBACK', 'Feedback'
        ADVICE = 'ADVICE', 'Advice'
        SUPPORT = 'SUPPORT', 'Support / good wishes'

    candidate = models.ForeignKey(Candidate, null=True, blank=True, on_delete=models.SET_NULL, related_name='suggestions')
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.SUGGESTION)
    message = models.TextField()
    name = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    tole_text = models.CharField(max_length=120, blank=True)
    is_handled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_kind_display()} — {self.name or "anonymous"}'
