"""In-app + email notifications. Add SMS later by extending `dispatch`."""
import logging

from django.conf import settings
from django.core.mail import send_mail

from .models import Notification

logger = logging.getLogger(__name__)


def _send_email(to_email, title, title_en, message, message_en, url):
    if not to_email:
        return
    link = f'{settings.SITE_URL}{url}' if url else settings.SITE_URL
    body = f'{title}\n{message}\n\n{title_en}\n{message_en}\n\n{link}\n\n— BAITESHWOR-4 JANAAWAZ'
    try:
        send_mail(f'{title} / {title_en}', body, settings.DEFAULT_FROM_EMAIL, [to_email], fail_silently=True)
    except Exception:  # never break a request because email failed
        logger.exception('Email could not be sent')


def notify(user, title, title_en='', message='', message_en='', url='', email=True):
    """Create an in-app notification for a registered user (and email them)."""
    note = Notification.objects.create(user=user, title=title, title_en=title_en,
                                       message=message, message_en=message_en, url=url)
    if email:
        _send_email(user.email, title, title_en, message, message_en, url)
    return note


def notify_reporter(issue, title, title_en='', message='', message_en='', url=None):
    """Notify the person who reported an issue: in-app for users, email for guests."""
    link = url or f'/track/{issue.tracking_code}/'
    if issue.reporter_id:
        link = url or f'/dashboard/my-report/{issue.pk}/'
        notify(issue.reporter, title, title_en, message, message_en, link,
               email=bool(issue.reporter.email or issue.reporter_email))
        if not issue.reporter.email and issue.reporter_email:
            _send_email(issue.reporter_email, title, title_en, message, message_en, link)
    elif issue.reporter_email:
        _send_email(issue.reporter_email, title, title_en, message, message_en, link)
