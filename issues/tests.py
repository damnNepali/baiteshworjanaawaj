from datetime import timedelta

from django.conf import settings
from django.core import mail
from django.core.exceptions import ValidationError
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from core.testing import BaseTestCase, image_bytes, upload
from issues import services
from issues.models import AuditLog, Issue, IssueMedia, ModerationFlag, Status
from notifications.models import Notification


class ReportCreationTests(BaseTestCase):
    def post_report(self, files=(), ajax=False, **over):
        data = self.report_payload(**over)
        if files:
            data['media'] = list(files)
        headers = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'} if ajax else {}
        return self.client.post(reverse('issues:report'), data, **headers)

    def test_guest_can_report_with_photo(self):
        r = self.post_report([upload()])
        issue = Issue.objects.get()
        self.assertRedirects(r, reverse('issues:report_success', args=[issue.tracking_code]))
        self.assertEqual(issue.status, Status.SUBMITTED)
        self.assertRegex(issue.tracking_code, r'^BJ-4-\d{4}$')
        self.assertEqual(issue.media.count(), 1)
        self.assertEqual(issue.ward, 4)
        self.assertTrue(issue.slug.startswith('road-problem-baiteshwor-4-'))
        self.assertTrue(issue.updates.filter(status=Status.SUBMITTED).exists())
        self.assertTrue(AuditLog.objects.filter(action='issue.created', issue=issue).exists())

    def test_tracking_codes_are_sequential_and_unique(self):
        self.post_report()
        self.post_report(title='Another different problem')
        codes = list(Issue.objects.order_by('id').values_list('tracking_code', flat=True))
        self.assertEqual(codes, ['BJ-4-0001', 'BJ-4-0002'])

    def test_ajax_success_returns_redirect_json(self):
        r = self.post_report([upload()], ajax=True)
        self.assertTrue(r.json()['ok'])
        self.assertIn('/report/success/', r.json()['redirect'])

    def test_validation_errors(self):
        r = self.post_report(ajax=True, title='ab', description='short', consent='', reporter_phone='abc')
        self.assertEqual(r.status_code, 400)
        errors = r.json()['errors']
        for field in ('title', 'description', 'consent', 'reporter_phone'):
            self.assertIn(field, errors)
        self.assertEqual(Issue.objects.count(), 0)

    def test_no_location_is_required(self):
        """Place is optional: no map point, no tole, no address."""
        r = self.post_report(ajax=True)
        self.assertTrue(r.json()['ok'], r.content)
        issue = Issue.objects.get()
        self.assertIsNone(issue.latitude)
        self.assertEqual(issue.tole_text, '')
        self.assertIsNone(issue.tole)

    def test_reporter_can_type_their_own_tole(self):
        self.post_report(tole_text='  नयाँ बस्ती  ')
        issue = Issue.objects.get()
        self.assertEqual(issue.tole_text, 'नयाँ बस्ती')
        self.assertEqual(issue.place_label('ne'), 'नयाँ बस्ती')

    def test_listed_tole_wins_over_typed_text(self):
        self.post_report(tole=self.tole.pk, tole_text='something else')
        issue = Issue.objects.get()
        self.assertEqual(issue.tole, self.tole)
        self.assertEqual(issue.tole_text, '')

    def test_form_has_no_map_picker(self):
        html = self.client.get(reverse('issues:report')).content.decode()
        self.assertNotIn('picker-map', html)
        self.assertNotIn('leaflet', html.lower())
        self.assertNotIn('name="latitude"', html)
        self.assertIn('name="tole_text"', html)

    def test_honeypot_blocks_bots_silently(self):
        r = self.post_report(website='http://spam.example')
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Issue.objects.count(), 0)

    def test_report_is_rate_limited(self):
        codes = [self.post_report(ajax=True, title='').status_code for _ in range(22)]
        self.assertEqual(codes[-1], 429)

    def test_reporter_notified_by_email_and_in_app(self):
        self.client.force_login(self.citizen)
        self.post_report(reporter_email='c@example.com')
        self.assertEqual(Notification.objects.filter(user=self.citizen).count(), 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('BJ-4-0001', mail.outbox[0].body)

    def test_logged_in_report_is_linked_to_user(self):
        self.client.force_login(self.citizen)
        self.post_report()
        self.assertEqual(Issue.objects.get().reporter, self.citizen)

    def test_success_page_only_for_owner(self):
        self.post_report()
        code = Issue.objects.get().tracking_code
        self.assertEqual(self.client.get(reverse('issues:report_success', args=[code])).status_code, 200)
        other = type(self.client)()
        self.assertEqual(other.get(reverse('issues:report_success', args=[code])).status_code, 302)


class MediaValidationTests(BaseTestCase):
    def post_media(self, f):
        return self.client.post(reverse('issues:report'), {**self.report_payload(), 'media': [f]},
                                HTTP_X_REQUESTED_WITH='XMLHttpRequest')

    def test_rejects_disallowed_extension(self):
        r = self.post_media(upload('virus.exe', b'MZ', 'application/octet-stream'))
        self.assertEqual(r.status_code, 400)
        self.assertIn('media', r.json()['errors'])

    def test_rejects_fake_image_with_image_extension(self):
        r = self.post_media(upload('photo.jpg', b'this is not an image at all', 'image/jpeg'))
        self.assertEqual(r.status_code, 400)

    def test_rejects_mismatched_signature(self):
        r = self.post_media(upload('photo.png', image_bytes('JPEG'), 'image/png'))
        self.assertEqual(r.status_code, 400)

    def test_rejects_corrupted_image(self):
        r = self.post_media(upload('photo.jpg', b'\xff\xd8\xff\xe0' + b'garbage' * 20, 'image/jpeg'))
        self.assertEqual(r.status_code, 400)

    @override_settings(UPLOAD_MAX_IMAGE_MB=0.0001)
    def test_rejects_oversized_image(self):
        r = self.post_media(upload())
        self.assertEqual(r.status_code, 400)
        self.assertIn('MB', r.json()['errors']['media'][0])

    def test_rejects_too_many_files(self):
        files = [upload(f'p{i}.jpg') for i in range(settings.UPLOAD_MAX_FILES + 1)]
        r = self.client.post(reverse('issues:report'), {**self.report_payload(), 'media': files},
                             HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(r.status_code, 400)

    def test_accepts_png_webp_and_mp4(self):
        video = b'\x00\x00\x00\x18ftypmp42' + b'\x00' * 64
        files = [upload('a.png', image_bytes('PNG'), 'image/png'), upload('b.webp', image_bytes('WEBP'), 'image/webp'),
                 upload('c.mp4', video, 'video/mp4')]
        r = self.client.post(reverse('issues:report'), {**self.report_payload(), 'media': files},
                             HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(r.status_code, 200, r.content)
        kinds = sorted(Issue.objects.get().media.values_list('media_type', flat=True))
        self.assertEqual(kinds, ['IMAGE', 'IMAGE', 'VIDEO'])

    def test_exif_metadata_is_stripped_and_image_resized(self):
        big = image_bytes('JPEG', (3000, 2000), exif=True)
        self.assertTrue(Image.open(__import__('io').BytesIO(big)).getexif())
        self.client.post(reverse('issues:report'), {**self.report_payload(), 'media': [upload('big.jpg', big)]})
        media = IssueMedia.objects.get()
        stored = Image.open(media.file.path)
        self.assertFalse(dict(stored.getexif()))
        self.assertLessEqual(max(stored.size), 1600)
        self.assertTrue(media.thumbnail)


class PrivacyAndVisibilityTests(BaseTestCase):
    def test_unverified_issue_is_not_public(self):
        issue = self.make_issue(Status.SUBMITTED)
        self.assertEqual(self.client.get(issue.get_absolute_url()).status_code, 404)
        self.assertNotContains(self.client.get(reverse('issues:list')), issue.title)
        self.assertEqual(self.client.get(reverse('issues:api_map_data')).json()['results'], [])

    def test_public_pages_never_leak_private_data(self):
        issue = self.make_issue(Status.VERIFIED, reporter_phone='9811112222', reporter_email='secret@example.com',
                                is_anonymous=True, reporter_name='Hidden Person')
        for url in (issue.get_absolute_url(), reverse('issues:list'), reverse('core:home'), reverse('issues:map'),
                    reverse('issues:api_issues'), reverse('issues:api_map_data'),
                    reverse('issues:api_issue_detail', args=[issue.pk])):
            html = self.client.get(url).content.decode()
            for secret in ('9811112222', 'secret@example.com', 'Hidden Person'):
                self.assertNotIn(secret, html, f'{secret} leaked on {url}')
        self.assertIn('गोप्य रिपोर्टर', self.client.get(issue.get_absolute_url()).content.decode())

    def test_named_reporter_is_shown_but_contact_is_not(self):
        issue = self.make_issue(Status.VERIFIED, reporter_phone='9811112222')
        html = self.client.get(issue.get_absolute_url()).content.decode()
        self.assertIn('Sita Sharma', html)
        self.assertNotIn('9811112222', html)

    def test_hidden_verified_issue_returns_404(self):
        issue = self.make_issue(Status.VERIFIED, is_public=False)
        self.assertEqual(self.client.get(issue.get_absolute_url()).status_code, 404)

    def test_staff_can_open_unpublished_issue(self):
        issue = self.make_issue(Status.SUBMITTED)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(issue.get_absolute_url()).status_code, 200)

    def test_detail_page_has_seo_tags(self):
        issue = self.make_issue(Status.VERIFIED)
        html = self.client.get(issue.get_absolute_url()).content.decode()
        self.assertIn('property="og:title"', html)
        self.assertIn('application/ld+json', html)
        self.assertIn('rel="canonical"', html)


class TrackingTests(BaseTestCase):
    def test_track_with_code_and_phone(self):
        issue = self.make_issue()
        r = self.client.post(reverse('issues:track'), {'code': issue.tracking_code.lower(), 'phone': '98-00000001'})
        self.assertRedirects(r, reverse('issues:track_detail', args=[issue.tracking_code]))
        self.assertEqual(self.client.get(reverse('issues:track_detail', args=[issue.tracking_code])).status_code, 200)

    def test_wrong_phone_does_not_reveal_issue(self):
        issue = self.make_issue()
        r = self.client.post(reverse('issues:track'), {'code': issue.tracking_code, 'phone': '9877777777'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.get(reverse('issues:track_detail', args=[issue.tracking_code])).status_code, 302)

    def test_track_is_rate_limited(self):
        codes = [self.client.post(reverse('issues:track'), {'code': 'BJ-4-0001', 'phone': '9800000000'}).status_code
                 for _ in range(22)]
        self.assertEqual(codes[-1], 429)


class WorkflowTests(BaseTestCase):
    def test_verify_publishes_and_notifies(self):
        issue = self.make_issue(reporter=self.citizen)
        services.change_status(issue, Status.VERIFIED, self.staff)
        issue.refresh_from_db()
        self.assertTrue(issue.is_verified)
        self.assertIsNotNone(issue.verified_at)
        self.assertEqual(self.client.get(issue.get_absolute_url()).status_code, 200)
        self.assertTrue(Notification.objects.filter(user=self.citizen, title__contains='प्रमाणित').exists())

    def test_resolved_requires_after_media(self):
        issue = self.make_issue(Status.IN_PROGRESS)
        with self.assertRaises(ValidationError):
            services.change_status(issue, Status.RESOLVED, self.staff)
        issue.refresh_from_db()
        self.assertEqual(issue.status, Status.IN_PROGRESS)
        services.save_media(issue, upload(), 'IMAGE', IssueMedia.Stage.AFTER)
        services.change_status(issue, Status.RESOLVED, self.staff)
        issue.refresh_from_db()
        self.assertEqual(issue.status, Status.RESOLVED)
        self.assertIsNotNone(issue.resolved_at)

    def test_reporter_can_confirm_fix(self):
        issue = self.make_issue(Status.RESOLVED, reporter=self.citizen)
        self.client.force_login(self.citizen)
        self.client.post(reverse('dashboard:my_report', args=[issue.pk]), {'action': 'confirm'})
        issue.refresh_from_db()
        self.assertEqual(issue.status, Status.CLOSED)
        self.assertIsNotNone(issue.closed_at)

    def test_reporter_can_dispute_fix(self):
        issue = self.make_issue(Status.RESOLVED, reporter=self.citizen)
        self.client.force_login(self.citizen)
        self.client.post(reverse('dashboard:my_report', args=[issue.pk]),
                         {'action': 'dispute', 'reason': 'The hole is still there.'})
        issue.refresh_from_db()
        self.assertEqual(issue.status, Status.IN_PROGRESS)
        self.assertTrue(issue.updates.filter(description__contains='still there').exists())

    def test_needs_info_loop(self):
        issue = self.make_issue(Status.SUBMITTED)
        services.change_status(issue, Status.NEEDS_INFO, self.staff, note='Add a photo please')
        self.client.post(reverse('issues:track'), {'code': issue.tracking_code, 'phone': issue.reporter_phone})
        url = reverse('issues:track_detail', args=[issue.tracking_code])
        self.assertContains(self.client.get(url), 'Add a photo please')
        self.client.post(url, {'action': 'add_info', 'message': 'Here is more detail', 'media': [upload()]})
        issue.refresh_from_db()
        self.assertEqual(issue.status, Status.SUBMITTED)
        self.assertEqual(issue.media.count(), 1)

    def test_people_cannot_act_on_other_users_reports(self):
        issue = self.make_issue(Status.RESOLVED, reporter=self.citizen)
        self.client.force_login(self.rep_user)
        self.assertEqual(self.client.post(reverse('dashboard:my_report', args=[issue.pk]), {'action': 'confirm'}).status_code, 404)
        issue.refresh_from_db()
        self.assertEqual(issue.status, Status.RESOLVED)

    def test_duplicate_merge(self):
        original = self.make_issue(Status.VERIFIED)
        dup = self.make_issue(Status.SUBMITTED, title='Same road broken again')
        services.merge_duplicate(dup, original, self.staff)
        dup.refresh_from_db()
        self.assertEqual(dup.status, Status.DUPLICATE)
        self.assertEqual(dup.duplicate_of, original)

    def test_check_constraint_blocks_bad_coordinates(self):
        from django.db import IntegrityError, transaction
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make_issue(latitude=200)


class DuplicateDetectionTests(BaseTestCase):
    def test_finds_nearby_same_category(self):
        near = self.make_issue(Status.VERIFIED)
        found = services.find_duplicates(self.cat.pk, 'road broken', 27.6502, 86.1302)
        self.assertEqual(found, [near])

    def test_ignores_far_or_other_category(self):
        self.make_issue(Status.VERIFIED)
        self.assertEqual(services.find_duplicates(self.cat.pk, 'x', 27.80, 86.30), [])
        self.assertEqual(services.find_duplicates(self.cat2.pk, 'x', 27.65, 86.13), [])

    def test_api_returns_matches(self):
        self.make_issue(Status.VERIFIED)
        r = self.client.get(reverse('issues:api_duplicates'), {'category': self.cat.pk, 'lat': 27.6501, 'lng': 86.1301, 'title': 'road'})
        self.assertEqual(len(r.json()['results']), 1)

    def test_api_bad_input_is_safe(self):
        self.assertEqual(self.client.get(reverse('issues:api_duplicates'), {'category': 'abc'}).json(), {'results': []})


class SearchAndListingTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.a = self.make_issue(Status.VERIFIED, title='Broken school road', description='Landslide damage')
        self.b = self.make_issue(Status.IN_PROGRESS, title='No water at tap', category=self.cat2, description='Dry tap')
        self.c = self.make_issue(Status.SUBMITTED, title='Hidden pending report')

    def test_only_public_issues_listed(self):
        r = self.client.get(reverse('issues:list'))
        self.assertContains(r, 'Broken school road')
        self.assertContains(r, 'No water at tap')
        self.assertNotContains(r, 'Hidden pending report')

    def test_keyword_search(self):
        r = self.client.get(reverse('issues:list'), {'q': 'landslide'})
        self.assertContains(r, 'Broken school road')
        self.assertNotContains(r, 'No water at tap')

    def test_search_by_nepali_category_name(self):
        r = self.client.get(reverse('issues:list'), {'q': 'खानेपानी'})
        self.assertContains(r, 'No water at tap')
        self.assertNotContains(r, 'Broken school road')

    def test_filters(self):
        self.assertNotContains(self.client.get(reverse('issues:list'), {'category': 'water'}), 'Broken school road')
        self.assertNotContains(self.client.get(reverse('issues:list'), {'status': 'VERIFIED'}), 'No water at tap')
        self.assertContains(self.client.get(reverse('issues:list'), {'tole': self.tole.pk}), 'Broken school road')

    def test_status_filter_cannot_reveal_pending(self):
        self.assertNotContains(self.client.get(reverse('issues:list'), {'status': 'SUBMITTED'}), 'Hidden pending report')

    def test_date_filter(self):
        Issue.objects.filter(pk=self.a.pk).update(created_at=timezone.now() - timedelta(days=90))
        r = self.client.get(reverse('issues:list'), {'date_from': (timezone.now() - timedelta(days=10)).date().isoformat()})
        self.assertNotContains(r, 'Broken school road')
        self.assertContains(r, 'No water at tap')

    def test_pagination(self):
        for i in range(15):
            self.make_issue(Status.VERIFIED, title=f'Extra issue {i}')
        page1 = self.client.get(reverse('issues:list'))
        self.assertEqual(len(page1.context['page'].object_list), settings.PAGE_SIZE)
        page2 = self.client.get(reverse('issues:list'), {'page': 2})
        self.assertEqual(page2.status_code, 200)
        self.assertTrue(page2.context['page'].object_list)
        self.assertEqual(self.client.get(reverse('issues:list'), {'page': 'junk'}).status_code, 200)

    def test_map_api_filters(self):
        results = self.client.get(reverse('issues:api_map_data'), {'category': 'road'}).json()['results']
        self.assertEqual([r['title'] for r in results], ['Broken school road'])

    def test_read_only_api_endpoints(self):
        self.assertEqual(self.client.get(reverse('issues:api_categories')).json()['results'][0]['slug'], 'road')
        stats = self.client.get(reverse('issues:api_statistics')).json()
        self.assertEqual(stats['verified'], 2)
        self.assertEqual(self.client.get(reverse('issues:api_issue_detail', args=[self.c.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('issues:api_issues')).status_code, 405)


class FlagAndShareTests(BaseTestCase):
    def test_public_can_flag_issue(self):
        issue = self.make_issue(Status.VERIFIED)
        self.client.post(reverse('issues:flag', args=[issue.slug]), {'reason': 'SPAM', 'description': 'looks fake'})
        flag = ModerationFlag.objects.get()
        self.assertEqual(flag.status, 'OPEN')

    def test_cannot_flag_unpublished_issue(self):
        issue = self.make_issue(Status.SUBMITTED)
        self.assertEqual(self.client.post(reverse('issues:flag', args=[issue.slug]), {'reason': 'SPAM'}).status_code, 404)

    def test_qr_code_is_svg(self):
        issue = self.make_issue(Status.VERIFIED)
        r = self.client.get(reverse('issues:qr', args=[issue.slug]))
        self.assertEqual(r['Content-Type'], 'image/svg+xml')
        self.assertIn(b'<svg', r.content)


class TypedPlaceTests(BaseTestCase):
    def test_typed_place_is_shown_publicly_and_searchable(self):
        issue = self.make_issue(Status.VERIFIED, tole=None, tole_text='Naya Basti', latitude=None, longitude=None)
        self.assertContains(self.client.get(issue.get_absolute_url()), 'Naya Basti')
        self.assertContains(self.client.get(reverse('issues:list')), 'Naya Basti')
        self.assertContains(self.client.get(reverse('issues:list'), {'q': 'naya basti'}), issue.title)

    def test_map_uses_tole_point_when_issue_has_no_coordinates(self):
        issue = self.make_issue(Status.VERIFIED, latitude=None, longitude=None)
        results = self.client.get(reverse('issues:api_map_data')).json()['results']
        self.assertEqual(len(results), 1)
        self.assertAlmostEqual(results[0]['lat'], 27.65, delta=0.003)
        self.assertEqual(results[0]['id'], issue.pk)

    def test_map_skips_issues_with_no_position_at_all(self):
        self.make_issue(Status.VERIFIED, tole=None, tole_text='Somewhere', latitude=None, longitude=None)
        self.assertEqual(self.client.get(reverse('issues:api_map_data')).json()['results'], [])

    def test_duplicates_found_by_tole_when_there_are_no_coordinates(self):
        existing = self.make_issue(Status.VERIFIED, title='Broken school road')
        found = services.find_duplicates(self.cat.pk, 'school road broken', tole_id=self.tole.pk)
        self.assertEqual(found, [existing])
        self.assertEqual(services.find_duplicates(self.cat.pk, 'school road broken', tole_text='nowhere'), [])

    def test_typed_place_visible_to_staff_and_owner(self):
        issue = self.make_issue(tole=None, tole_text='Naya Basti', reporter=self.citizen)
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(reverse('dashboard:staff_review', args=[issue.pk])), 'Naya Basti')
        self.client.force_login(self.citizen)
        self.assertContains(self.client.get(reverse('dashboard:my_report', args=[issue.pk])), 'Naya Basti')
