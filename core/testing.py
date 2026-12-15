"""Shared helpers for the test suite."""
import shutil
import tempfile
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from issues.models import Category, Issue, Status, Tole
from representatives.models import Representative

User = get_user_model()
_MEDIA = tempfile.mkdtemp(prefix='janaawaz-test-media-')


def image_bytes(fmt='JPEG', size=(320, 200), exif=False):
    img = Image.new('RGB', size, (120, 160, 200))
    buf = BytesIO()
    kwargs = {}
    if exif and fmt == 'JPEG':
        ex = Image.Exif()
        ex[0x010F] = 'SecretCam'          # camera make
        ex[0x0132] = '2026:09:30 10:00:00'  # timestamp
        kwargs['exif'] = ex
    img.save(buf, fmt, **kwargs)
    return buf.getvalue()


def upload(name='photo.jpg', data=None, content_type='image/jpeg'):
    return SimpleUploadedFile(name, data if data is not None else image_bytes(), content_type=content_type)


@override_settings(MEDIA_ROOT=_MEDIA)
class BaseTestCase(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()

    def setUp(self):
        cache.clear()
        self.cat = Category.objects.create(slug='road', name_ne='सडक', name_en='Roads', icon='ti-road', color='#E9704A')
        self.cat2 = Category.objects.create(slug='water', name_ne='खानेपानी', name_en='Water', icon='ti-droplet', color='#2F6FD0')
        self.tole = Tole.objects.create(name_ne='बजार', name_en='Bazaar', ward=4, latitude=27.65, longitude=86.13)
        self.citizen = User.objects.create_user('citizen', 'c@example.com', 'pass12345', first_name='Sita')
        self.staff = User.objects.create_user('mod', 'm@example.com', 'pass12345', is_staff=True)
        self.rep_user = User.objects.create_user('rep', 'r@example.com', 'pass12345')
        self.rep = Representative.objects.create(user=self.rep_user, name='Test Rep', position='Ward member',
                                                 organization='Ward office', verified=True)

    def make_issue(self, status=Status.SUBMITTED, **kw):
        defaults = dict(title='School road is damaged', description='The road to school is broken and unsafe.',
                        category=self.cat, tole=self.tole, latitude=27.65, longitude=86.13,
                        reporter_name='Sita Sharma', reporter_phone='9800000001', reporter_email='sita@example.com',
                        status=status, is_verified=status not in (Status.SUBMITTED, Status.NEEDS_INFO, Status.REJECTED))
        defaults.update(kw)
        return Issue.objects.create(**defaults)

    def report_payload(self, **over):
        data = {'title': 'School road is damaged', 'category': self.cat.pk,
                'description': 'The road to school is broken after the landslide and it is unsafe.',
                'reporter_name': 'Sita Sharma',
                'reporter_phone': '9800000001', 'consent': 'on'}
        data.update(over)
        return data


def cleanup_media():
    shutil.rmtree(_MEDIA, ignore_errors=True)
