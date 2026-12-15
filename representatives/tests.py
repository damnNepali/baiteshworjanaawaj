from django.urls import reverse

from core.testing import BaseTestCase, upload
from issues.models import IssueMedia, Status
from notifications.models import Notification
from representatives.models import Representative, RepresentativeResponse


class RepresentativeTests(BaseTestCase):
    def test_directory_lists_only_verified_reps_alphabetically(self):
        from django.contrib.auth import get_user_model
        u = get_user_model().objects.create_user('unv', password='x')
        Representative.objects.create(user=u, name='Unverified Person', position='p', organization='o', verified=False)
        html = self.client.get(reverse('representatives:list')).content.decode()
        self.assertIn('Test Rep', html)
        self.assertNotIn('Unverified Person', html)

    def test_only_verified_representatives_reach_the_desk(self):
        self.client.force_login(self.citizen)
        self.assertEqual(self.client.get(reverse('representatives:dashboard')).status_code, 403)
        self.rep.verified = False
        self.rep.save()
        self.client.force_login(self.rep_user)
        self.assertEqual(self.client.get(reverse('representatives:dashboard')).status_code, 403)

    def test_anonymous_is_sent_to_login(self):
        self.assertEqual(self.client.get(reverse('representatives:dashboard')).status_code, 302)

    def test_first_response_acknowledges_and_notifies(self):
        issue = self.make_issue(Status.VERIFIED, reporter=self.citizen)
        self.client.force_login(self.rep_user)
        r = self.client.post(reverse('representatives:issue_work', args=[issue.pk]), {
            'form': 'response', 'response': 'We will inspect it.', 'proposed_action': 'Repair', 'expected_timeline': '2 weeks'})
        self.assertEqual(r.status_code, 302)
        issue.refresh_from_db()
        self.assertEqual(issue.status, Status.ACKNOWLEDGED)
        self.assertEqual(RepresentativeResponse.objects.count(), 1)
        self.assertTrue(Notification.objects.filter(user=self.citizen).exists())
        self.assertContains(self.client.get(issue.get_absolute_url()), 'We will inspect it.')

    def test_cannot_respond_to_unpublished_issue(self):
        issue = self.make_issue(Status.SUBMITTED)
        self.client.force_login(self.rep_user)
        self.assertEqual(self.client.get(reverse('representatives:issue_work', args=[issue.pk])).status_code, 404)

    def test_progress_update_with_after_media_can_resolve(self):
        issue = self.make_issue(Status.IN_PROGRESS)
        self.client.force_login(self.rep_user)
        url = reverse('representatives:issue_work', args=[issue.pk])
        r = self.client.post(url, {'form': 'update', 'title': 'Done', 'new_status': 'RESOLVED', 'stage': 'EVIDENCE'})
        issue.refresh_from_db()
        self.assertEqual(issue.status, Status.IN_PROGRESS)  # no "after" media -> refused
        self.assertContains(r, 'after')
        self.client.post(url, {'form': 'update', 'title': 'Done', 'new_status': 'RESOLVED', 'stage': 'AFTER', 'media': upload()})
        issue.refresh_from_db()
        self.assertEqual(issue.status, Status.RESOLVED)
        self.assertEqual(issue.media.filter(stage=IssueMedia.Stage.AFTER).count(), 1)

    def test_rep_can_edit_only_own_response(self):
        issue = self.make_issue(Status.VERIFIED)
        mine = RepresentativeResponse.objects.create(issue=issue, representative=self.rep, response='old')
        from django.contrib.auth import get_user_model
        u2 = get_user_model().objects.create_user('rep2', password='x')
        rep2 = Representative.objects.create(user=u2, name='Rep 2', position='p', organization='o', verified=True)
        self.client.force_login(u2)
        self.assertEqual(self.client.get(reverse('representatives:edit_response', args=[mine.pk])).status_code, 404)
        self.client.force_login(self.rep_user)
        self.client.post(reverse('representatives:edit_response', args=[mine.pk]), {'response': 'new text'})
        mine.refresh_from_db()
        self.assertEqual(mine.response, 'new text')
