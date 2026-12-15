"""Upload checks for civic files: the extension and the first bytes must agree."""
import os

from django.core.exceptions import ValidationError

from issues.validators import _sniff

DOC_EXT = {'.pdf': 'pdf', '.jpg': 'jpeg', '.jpeg': 'jpeg', '.png': 'png', '.webp': 'webp'}
POSTER_EXT = {'.jpg': 'jpeg', '.jpeg': 'jpeg', '.png': 'png', '.webp': 'webp'}
VIDEO_EXT = {'.mp4': 'mp4', '.webm': 'webm', '.mov': 'mp4'}


def _check(upload, allowed, limit_mb, kinds_msg):
    if getattr(upload, '_committed', False):  # already stored earlier: checked when it was uploaded
        return
    ext = os.path.splitext(upload.name)[1].lower()
    if ext not in allowed:
        raise ValidationError(f'यो फाइल प्रकार मिलेन। {kinds_msg} मात्र। / Only {kinds_msg}.')
    if upload.size > limit_mb * 1024 * 1024:
        raise ValidationError(f'फाइल {limit_mb} MB भन्दा ठूलो छ। / File is larger than {limit_mb} MB.')
    if hasattr(upload, 'seek'):
        upload.seek(0)
        head = upload.read(16)
        upload.seek(0)
        sig = 'pdf' if head.startswith(b'%PDF') else _sniff(head)
        if sig != allowed[ext]:
            raise ValidationError('फाइलको सामग्री यसको प्रकारसँग मिल्दैन। / File content does not match its type.')


def validate_document(upload):
    _check(upload, DOC_EXT, 8, 'PDF, JPG, PNG, WEBP')


def validate_poster(upload):
    _check(upload, POSTER_EXT, 8, 'JPG, PNG, WEBP')


def validate_video(upload):
    _check(upload, VIDEO_EXT, 80, 'MP4, WEBM')
