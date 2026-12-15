from django.db import models


class FAQ(models.Model):
    question_ne = models.CharField(max_length=255)
    question_en = models.CharField(max_length=255, blank=True)
    answer_ne = models.TextField()
    answer_en = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'FAQ'
        verbose_name_plural = 'FAQs'

    def __str__(self):
        return self.question_en or self.question_ne


class ContactMessage(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    subject = models.CharField(max_length=160)
    message = models.TextField()
    is_handled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.subject} — {self.name}'


class SiteSetting(models.Model):
    key = models.CharField(max_length=60, unique=True)
    value = models.TextField(blank=True)
    note = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return self.key

    @classmethod
    def get(cls, key, default=''):
        row = cls.objects.filter(key=key).first()
        return row.value if row and row.value else default
