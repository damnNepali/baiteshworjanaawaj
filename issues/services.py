"""Business logic for issues: media processing, duplicates, status workflow."""
import math
import re
import uuid
from io import BytesIO

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from PIL import Image, ImageOps

from notifications.services import notify_reporter

from .models import AuditLog, Issue, IssueMedia, IssueUpdate, Priority, Status

# status -> (title_ne, title_en, text_ne, text_en)
STATUS_TEXT = {
    Status.SUBMITTED: ('समस्या दर्ता भयो', 'Issue submitted',
                       'तपाईंको समस्या समीक्षाका लागि प्राप्त भयो।', 'Your issue was received for review.'),
    Status.NEEDS_INFO: ('थप जानकारी माग गरियो', 'More information requested',
                        'समीक्षकले थप जानकारी वा प्रमाण मागेका छन्।', 'The reviewer asked for more information or evidence.'),
    Status.VERIFIED: ('समस्या प्रमाणित भयो', 'Issue verified',
                      'समस्या प्रमाणित भई सार्वजनिक रूपमा प्रकाशित भयो।', 'The issue was verified and published.'),
    Status.ACKNOWLEDGED: ('प्रतिनिधिको प्रतिक्रिया प्राप्त', 'Representative responded',
                          'सम्बन्धित प्रतिनिधिले समस्यामा प्रतिक्रिया दिए।', 'A representative responded to the issue.'),
    Status.IN_PROGRESS: ('काम सुरु भयो', 'Work in progress',
                         'समस्या समाधानको काम अगाडि बढेको छ।', 'Work on this issue is under way.'),
    Status.RESOLVED: ('समस्या समाधान भयो', 'Issue resolved',
                      'समाधानको प्रमाणसहित समस्या समाधान भएको जनाइएको छ। कृपया पुष्टि गर्नुहोस्।',
                      'The issue was marked resolved with evidence. Please confirm.'),
    Status.CLOSED: ('समस्या बन्द भयो', 'Issue closed',
                    'रिपोर्टरले समाधान पुष्टि गरे।', 'The reporter confirmed the fix.'),
    Status.REJECTED: ('समस्या अस्वीकृत', 'Issue rejected',
                      'यो रिपोर्ट सार्वजनिक गर्न मिलेन।', 'This report could not be published.'),
    Status.DUPLICATE: ('दोहोरिएको समस्या', 'Marked as duplicate',
                       'यो समस्या अर्को रिपोर्टसँग मिलाइयो।', 'This report was merged with an existing issue.'),
}

STAFF_ONLY_STATUSES = {Status.VERIFIED, Status.REJECTED, Status.NEEDS_INFO, Status.DUPLICATE, Status.SUBMITTED}
REP_STATUSES = [Status.IN_PROGRESS, Status.RESOLVED]


# ---------- media ----------
def _to_jpeg_bytes(img, max_side, quality):
    copy = img.copy()
    copy.thumbnail((max_side, max_side))
    buf = BytesIO()
    copy.save(buf, 'JPEG', quality=quality, optimize=True)
    return buf.getvalue()


def process_image(upload):
    """Return (main_jpeg_bytes, thumb_jpeg_bytes). Re-encoding strips EXIF/GPS data."""
    upload.seek(0)
    img = ImageOps.exif_transpose(Image.open(upload))
    if img.mode in ('RGBA', 'LA', 'P'):
        img = img.convert('RGBA')
        background = Image.new('RGB', img.size, (255, 255, 255))
        background.paste(img, mask=img.split()[-1])
        img = background
    elif img.mode != 'RGB':
        img = img.convert('RGB')
    return _to_jpeg_bytes(img, 1600, 82), _to_jpeg_bytes(img, 520, 78)


def save_media(issue, upload, kind, stage=IssueMedia.Stage.EVIDENCE, user=None, caption='', update=None, is_demo=False):
    media = IssueMedia(issue=issue, media_type=kind, stage=stage, uploaded_by=user,
                       caption=caption, update=update, is_demo=is_demo)
    if kind == 'IMAGE':
        main, thumb = process_image(upload)
        media.file.save(f'{uuid.uuid4().hex}.jpg', ContentFile(main), save=False)
        media.thumbnail.save(f'{uuid.uuid4().hex}.jpg', ContentFile(thumb), save=False)
    else:
        media.file = upload
    media.save()
    return media


# ---------- duplicates ----------
def _haversine_km(lat1, lng1, lat2, lng2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _keywords(text):
    return {w for w in re.split(r'[\s,.\-–—/।|()]+', (text or '').lower()) if len(w) > 2}


def find_duplicates(category_id, title='', lat=None, lng=None, limit=3, tole_id=None, tole_text=''):
    """Similar open issues: same category and within ~350 m, else same category with shared title words."""
    candidates = (Issue.objects.exclude(status__in=[Status.REJECTED, Status.DUPLICATE, Status.CLOSED])
                  .filter(category_id=category_id).select_related('category', 'tole'))
    results = []
    words = _keywords(title)
    if lat is not None and lng is not None:
        box = 0.02
        nearby = candidates.filter(latitude__range=(lat - box, lat + box), longitude__range=(lng - box, lng + box))
        for issue in nearby:
            dist = _haversine_km(lat, lng, issue.latitude, issue.longitude)
            shared = len(words & _keywords(issue.title))
            if dist <= 0.35 or (dist <= 1.0 and shared >= 1):
                results.append((dist - shared * 0.2, issue))
    elif words:
        query = Q()
        for w in list(words)[:6]:
            query |= Q(title__icontains=w)
        pool = candidates
        if tole_id:
            pool = pool.filter(tole_id=tole_id)
        elif tole_text.strip():
            pool = pool.filter(Q(tole_text__icontains=tole_text.strip()) | Q(tole__name_ne__icontains=tole_text.strip())
                               | Q(tole__name_en__icontains=tole_text.strip()))
        for issue in pool.filter(query)[:10]:
            results.append((1 - len(words & _keywords(issue.title)) * 0.1, issue))
    results.sort(key=lambda pair: pair[0])
    return [issue for _, issue in results[:limit]]


# ---------- creation ----------
def _audit(actor, action, issue, detail=''):
    return AuditLog.objects.create(actor=actor if getattr(actor, 'pk', None) else None,
                                   action=action, issue=issue, detail=detail)


@transaction.atomic
def create_issue(data, media_pairs, user=None):
    """data: cleaned ReportForm data. media_pairs: [(upload, 'IMAGE'|'VIDEO')]."""
    from django.conf import settings
    d = settings.WARD_DEFAULTS
    issue = Issue.objects.create(
        title=data['title'], description=data['description'], category=data['category'],
        province=d['province'], district=d['district'], municipality=d['municipality'], ward=d['ward'],
        tole=data.get('tole'), tole_text=data.get('tole_text', '') if not data.get('tole') else '',
        address=data.get('address', ''),
        latitude=data.get('latitude'), longitude=data.get('longitude'),
        households_affected=data.get('households_affected'),
        reporter=user if user and user.is_authenticated else None,
        reporter_name=data['reporter_name'], reporter_phone=data['reporter_phone'],
        reporter_email=data.get('reporter_email', ''), is_anonymous=data.get('is_anonymous', False),
    )
    for upload, kind in media_pairs:
        save_media(issue, upload, kind, IssueMedia.Stage.EVIDENCE, user if user and user.is_authenticated else None)
    ne, en, text_ne, text_en = STATUS_TEXT[Status.SUBMITTED]
    IssueUpdate.objects.create(issue=issue, title=ne, title_en=en, status=Status.SUBMITTED,
                               description='', kind=IssueUpdate.Kind.STATUS)
    _audit(user, 'issue.created', issue, f'Category {issue.category.slug}, {len(media_pairs)} media')
    notify_reporter(issue, ne, en, f'{text_ne} ({issue.tracking_code})', f'{text_en} ({issue.tracking_code})')
    return issue


# ---------- workflow ----------
@transaction.atomic
def change_status(issue, new_status, actor=None, note='', title='', title_en='', priority=None,
                  kind=IssueUpdate.Kind.STATUS, public=True, notify=True):
    """Move an issue to a new status: timeline entry + audit log + notification."""
    new_status = Status(new_status)
    if new_status == Status.RESOLVED and not issue.media.filter(stage=IssueMedia.Stage.AFTER).exists():
        raise ValidationError('समाधान भनी चिन्ह लगाउन "पछि" (after) फोटो/भिडियो अनिवार्य छ। / '
                              'An "after" photo or video is required to mark an issue resolved.')
    old = issue.status
    now = timezone.now()
    issue.status = new_status
    if priority:
        issue.priority = Priority(priority)
    if new_status == Status.VERIFIED:
        issue.is_verified = True
        issue.verified_at = issue.verified_at or now
    if new_status in (Status.SUBMITTED, Status.NEEDS_INFO, Status.REJECTED, Status.DUPLICATE):
        issue.is_verified = issue.is_verified and new_status not in (Status.REJECTED, Status.DUPLICATE)
    if new_status == Status.RESOLVED:
        issue.resolved_at = now
    if new_status == Status.CLOSED:
        issue.closed_at = now
    if new_status == Status.IN_PROGRESS and old in (Status.RESOLVED, Status.CLOSED):
        issue.resolved_at = issue.closed_at = None
    issue.save()

    t_ne, t_en, text_ne, text_en = STATUS_TEXT[new_status]
    update = IssueUpdate.objects.create(
        issue=issue, kind=kind, title=title or t_ne, title_en=title_en or t_en, description=note,
        status=new_status, created_by=actor if getattr(actor, 'pk', None) else None,
        is_public=public and new_status not in (Status.NEEDS_INFO, Status.REJECTED, Status.DUPLICATE))
    _audit(actor, f'status.{old}->{new_status}', issue, note)
    if notify:
        notify_reporter(issue, t_ne, t_en, f'{text_ne} {note}'.strip(), f'{text_en} {note}'.strip())
    return update


@transaction.atomic
def add_progress_update(issue, actor, title, description='', upload=None, kind=None, stage=IssueMedia.Stage.EVIDENCE,
                        new_status=None):
    """Post a progress update (optionally with media and a status change)."""
    if upload is not None:
        from .validators import validate_media_file
        kind_media = validate_media_file(upload)
    update = IssueUpdate.objects.create(issue=issue, kind=IssueUpdate.Kind.UPDATE, title=title,
                                        description=description, status=issue.status,
                                        created_by=actor if getattr(actor, 'pk', None) else None)
    if upload is not None:
        save_media(issue, upload, kind_media, stage, actor, update=update)
    _audit(actor, 'update.added', issue, title)
    if new_status and new_status != issue.status:
        change_status(issue, new_status, actor, note=description, title=title)
    else:
        notify_reporter(issue, 'नयाँ अपडेट: ' + title, 'New update: ' + title, description, description)
    return update


def merge_duplicate(issue, original, actor):
    issue.duplicate_of = original
    issue.save(update_fields=['duplicate_of'])
    return change_status(issue, Status.DUPLICATE, actor,
                         note=f'Merged with {original.tracking_code}')


def citizen_confirm(issue, actor=None):
    return change_status(issue, Status.CLOSED, actor, note='')


def citizen_dispute(issue, reason, actor=None):
    return change_status(issue, Status.IN_PROGRESS, actor, note=reason,
                         title='रिपोर्टरले समाधानमा असहमति जनाए', title_en='Reporter disputed the fix')


def owner_add_info(issue, actor, message, media_pairs):
    """Reporter answers a 'needs information' request."""
    update = IssueUpdate.objects.create(issue=issue, kind=IssueUpdate.Kind.INFO, title='रिपोर्टरबाट थप जानकारी',
                                        title_en='More information from reporter', description=message,
                                        status=issue.status, created_by=actor if getattr(actor, 'pk', None) else None,
                                        is_public=False)
    for upload, kind in media_pairs:
        save_media(issue, upload, kind, IssueMedia.Stage.EVIDENCE, actor if getattr(actor, 'pk', None) else None,
                   update=update)
    _audit(actor, 'info.added', issue, message[:200])
    if issue.status == Status.NEEDS_INFO:
        change_status(issue, Status.SUBMITTED, actor, note='', notify=False, public=False,
                      title='रिपोर्टरले जानकारी पठाए', title_en='Reporter sent the information')
    return update
