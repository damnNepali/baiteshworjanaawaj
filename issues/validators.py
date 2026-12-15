"""Upload validation. We never trust the file extension alone: the first bytes
of the file (its 'magic number') must match, and images must open in Pillow."""
import os

from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image

IMAGE_EXT = {'.jpg', '.jpeg', '.png', '.webp'}
VIDEO_EXT = {'.mp4', '.mov', '.webm'}


def _sniff(header):
    if header.startswith(b'\xff\xd8\xff'):
        return 'jpeg'
    if header.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'png'
    if header[:4] == b'RIFF' and header[8:12] == b'WEBP':
        return 'webp'
    if header[4:8] == b'ftyp':
        return 'mp4'
    if header.startswith(b'\x1a\x45\xdf\xa3'):
        return 'webm'
    return None


EXT_TO_SIG = {'.jpg': 'jpeg', '.jpeg': 'jpeg', '.png': 'png', '.webp': 'webp',
              '.mp4': 'mp4', '.mov': 'mp4', '.webm': 'webm'}


def validate_media_file(upload):
    """Return 'IMAGE' or 'VIDEO' or raise ValidationError (bilingual message)."""
    ext = os.path.splitext(upload.name)[1].lower()
    if ext not in IMAGE_EXT | VIDEO_EXT:
        raise ValidationError('यो फाइल प्रकार मिलेन। JPG, PNG, WEBP, MP4, MOV वा WEBM मात्र। / Unsupported file type.')
    is_image = ext in IMAGE_EXT
    limit_mb = settings.UPLOAD_MAX_IMAGE_MB if is_image else settings.UPLOAD_MAX_VIDEO_MB
    if upload.size > limit_mb * 1024 * 1024:
        raise ValidationError(f'फाइल {limit_mb} MB भन्दा ठूलो छ। / File is larger than {limit_mb} MB.')
    if upload.size == 0:
        raise ValidationError('फाइल खाली छ। / The file is empty.')

    upload.seek(0)
    signature = _sniff(upload.read(16))
    upload.seek(0)
    if signature != EXT_TO_SIG[ext]:
        raise ValidationError('फाइलको सामग्री यसको प्रकारसँग मिल्दैन। / File content does not match its type.')

    if is_image:
        try:
            img = Image.open(upload)
            img.verify()
        except Exception:
            raise ValidationError('तस्बिर खोल्न सकिएन। / The image is corrupted.')
        finally:
            upload.seek(0)
    return 'IMAGE' if is_image else 'VIDEO'


def validate_media_files(files):
    """Validate a list of uploads. Returns (valid_pairs, error_messages)."""
    errors, valid = [], []
    if len(files) > settings.UPLOAD_MAX_FILES:
        errors.append(f'अधिकतम {settings.UPLOAD_MAX_FILES} फाइल मात्र। / Maximum {settings.UPLOAD_MAX_FILES} files.')
        files = files[:settings.UPLOAD_MAX_FILES]
    for f in files:
        try:
            valid.append((f, validate_media_file(f)))
        except ValidationError as exc:
            errors.append(f'{f.name}: {exc.messages[0]}')
    return valid, errors
