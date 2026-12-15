from django.conf import settings
from django.db import models


class Representative(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='representative')
    name = models.CharField(max_length=120)
    position = models.CharField(max_length=120)
    organization = models.CharField(max_length=160)
    photo = models.ImageField(upload_to='representatives/', blank=True)
    bio = models.TextField(blank=True)
    verified = models.BooleanField(default=False, help_text='Only verified representatives can respond.')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} — {self.position}'


class RepresentativeResponse(models.Model):
    issue = models.ForeignKey('issues.Issue', on_delete=models.CASCADE, related_name='responses')
    representative = models.ForeignKey(Representative, on_delete=models.CASCADE, related_name='responses')
    response = models.TextField()
    proposed_action = models.TextField(blank=True)
    expected_timeline = models.CharField(max_length=160, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'{self.representative.name} on {self.issue.tracking_code}'
