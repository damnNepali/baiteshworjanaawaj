from django.urls import reverse

from core.testing import BaseTestCase
from issues.models import AuditLog, ModerationFlag, Status
from notifications import services as notif
from notifications.models import Notification


class CitizenDashboardTests(BaseTestCase):
    def test_login_required(self):
        for name in ('dashboard:home', 'dashboard:my_reports', 'dashboard:notifications'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 302)

    def test_my_reports_shows_only_own(self):
        mine = self.make_issue(reporter=self.citizen, title='My own report')
        self.make_issue(reporter=self.rep_user, title='Someone elses report')
        self.client.force_login(self.citizen)
        html = self.client.get(reverse('dashboard:my_reports')).content.decode()
        self.assertIn('My own report', html)
        self.assertNotIn('Someone elses report', html)

    def test_cannot_open_other_users_report(self):
        other = self.make_issue(reporter=self.rep_user)
        self.client.force_login(self.citizen)
        self.assertEqual(self.client.get(reverse('dashboard:my_report', args=[other.pk])).status_code, 404)

    def test_notifications_list_and_mark_read(self):
        notif.notify(self.citizen, 'शीर्षक', 'Title', 'सन्देश', 'Message', '/x/')
        self.client.force_login(self.citizen)
        self.assertContains(self.client.get(reverse('dashboard:notifications')), 'शीर्षक')
        self.assertEqual(Notification.objects.filter(user=self.citizen, is_read=False).count(), 1)
        self.client.post(reverse('dashboard:notifications'))
        self.assertEqual(Notification.objects.filter(user=self.citizen, is_read=False).count(), 0)

    def test_notifications_are_private(self):
        notif.notify(self.rep_user, 'Secret note', '', '', '', '/x/')
        self.client.force_login(self.citizen)
        self.assertNotContains(self.client.get(reverse('dashboard:notifications')), 'Secret note')

    def test_english_notification_text(self):
        notif.notify(self.citizen, 'नेपाली शीर्षक', 'English title')
        self.client.force_login(self.citizen)
        self.client.post(reverse('core:set_language'), {'lang': 'en'})
        self.assertContains(self.client.get(reverse('dashboard:notifications')), 'English title')


class StaffPermissionTests(BaseTestCase):
    def test_anonymous_redirected_and_citizen_forbidden(self):
        issue = self.make_issue()
        urls = [reverse('dashboard:staff_home'), reverse('dashboard:staff_queue'), reverse('dashboard:staff_flags'),
                reverse('dashboard:staff_audit'), reverse('dashboard:staff_review', args=[issue.pk])]
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 302, url)
        self.client.force_login(self.citizen)
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 403, url)

    def test_staff_can_open_all_screens(self):
        issue = self.make_issue(Status.VERIFIED)
        self.client.force_login(self.staff)
        for url in [reverse('dashboard:staff_home'), reverse('dashboard:staff_queue'), reverse('dashboard:staff_flags'),
                    reverse('dashboard:staff_audit'), reverse('dashboard:staff_review', args=[issue.pk]),
                    reverse('dashboard:staff_card', args=[issue.pk])]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_reporter_contact_visible_to_staff_only(self):
        issue = self.make_issue(reporter_phone='9855555555')
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(reverse('dashboard:staff_review', args=[issue.pk])), '9855555555')
        self.client.force_login(self.citizen)
        self.assertNotContains(self.client.get(reverse('dashboard:my_reports')), '9855555555')


class StaffReviewActionTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.issue = self.make_issue(reporter=self.citizen)
        self.url = reverse('dashboard:staff_review', args=[self.issue.pk])
        self.client.force_login(self.staff)

    def act(self, **data):
        return self.client.post(self.url, data)

    def test_verify(self):
        self.act(action='verify', priority='HIGH', message='')
        self.issue.refresh_from_db()
        self.assertEqual(self.issue.status, Status.VERIFIED)
        self.assertEqual(self.issue.priority, 'HIGH')
        self.assertTrue(AuditLog.objects.filter(actor=self.staff, issue=self.issue, action__startswith='status.').exists())

    def test_reject_requires_reason(self):
        r = self.act(action='reject', message='')
        self.issue.refresh_from_db()
        self.assertEqual(self.issue.status, Status.SUBMITTED)
        self.assertEqual(r.status_code, 200)
        self.act(action='reject', message='Personal attack')
        self.issue.refresh_from_db()
        self.assertEqual(self.issue.status, Status.REJECTED)
        self.assertEqual(self.client.get(self.issue.get_absolute_url()).status_code, 200)  # staff can still open
        self.client.logout()
        self.assertEqual(self.client.get(self.issue.get_absolute_url()).status_code, 404)

    def test_request_info_notifies_reporter(self):
        self.act(action='needs_info', message='Add the exact spot')
        self.issue.refresh_from_db()
        self.assertEqual(self.issue.status, Status.NEEDS_INFO)
        self.assertTrue(Notification.objects.filter(user=self.citizen, message__contains='exact spot').exists())

    def test_priority_and_note(self):
        self.act(action='priority', priority='URGENT')
        self.act(action='note', message='Call the ward office')
        self.issue.refresh_from_db()
        self.assertEqual(self.issue.priority, 'URGENT')
        self.assertEqual(self.issue.staff_note, 'Call the ward office')
        self.client.logout()
        self.assertNotContains(self.client.get(reverse('issues:track')), 'Call the ward office')

    def test_duplicate_merge_via_form(self):
        original = self.make_issue(Status.VERIFIED, title='Original')
        self.act(action='duplicate', duplicate_code=original.tracking_code)
        self.issue.refresh_from_db()
        self.assertEqual(self.issue.status, Status.DUPLICATE)
        self.assertEqual(self.issue.duplicate_of, original)

    def test_duplicate_with_unknown_code_is_refused(self):
        self.act(action='duplicate', duplicate_code='BJ-4-9999')
        self.issue.refresh_from_db()
        self.assertEqual(self.issue.status, Status.SUBMITTED)

    def test_resolving_without_after_media_is_blocked(self):
        self.issue.status = Status.IN_PROGRESS
        self.issue.save()
        self.act(action='status', status='RESOLVED')
        self.issue.refresh_from_db()
        self.assertEqual(self.issue.status, Status.IN_PROGRESS)

    def test_queue_search_and_filter(self):
        self.make_issue(Status.VERIFIED, title='Verified thing')
        html = self.client.get(reverse('dashboard:staff_queue')).content.decode()
        self.assertIn('School road is damaged', html)
        self.assertNotIn('Verified thing', html)
        self.assertIn('Verified thing', self.client.get(reverse('dashboard:staff_queue'), {'status': 'VERIFIED'}).content.decode())
        self.assertIn('Verified thing', self.client.get(reverse('dashboard:staff_queue'), {'status': 'all', 'q': 'verified'}).content.decode())


class FlagModerationTests(BaseTestCase):
    def test_flag_can_be_actioned_and_hides_issue(self):
        issue = self.make_issue(Status.VERIFIED)
        flag = ModerationFlag.objects.create(issue=issue, reason='PRIVACY', description='shows a house number')
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(reverse('dashboard:staff_flags')), 'house number')
        self.client.post(reverse('dashboard:staff_flag_resolve', args=[flag.pk]), {'outcome': 'ACTIONED', 'hide': '1'})
        flag.refresh_from_db()
        issue.refresh_from_db()
        self.assertEqual(flag.status, 'ACTIONED')
        self.assertFalse(issue.is_public)
        self.assertEqual(self.client.get(reverse('issues:list')).context['total'], 0)

    def test_flag_resolution_requires_staff(self):
        flag = ModerationFlag.objects.create(issue=self.make_issue(Status.VERIFIED), reason='SPAM')
        self.client.force_login(self.citizen)
        self.assertEqual(self.client.post(reverse('dashboard:staff_flag_resolve', args=[flag.pk]), {'outcome': 'DISMISSED'}).status_code, 403)
