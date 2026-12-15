from django.urls import reverse

from core.testing import BaseTestCase

from .defaults import ensure_default
from .models import Candidate, Suggestion


class CandidateProfileTests(BaseTestCase):
    def test_profile_page_renders_with_starter_content(self):
        r = self.client.get(reverse('candidate:profile'))
        self.assertEqual(r.status_code, 200)
        html = r.content.decode()
        self.assertIn('बिनोद कुमार दाहाल', html)
        self.assertNotIn('पार्टी', html)
        self.assertIn('सजिलो कम्प्युटर सेन्टर', html)
        self.assertIn('binod-kumar-dahal.jpg', html)
        self.assertIn('id="suggest"', html)

    def test_english_version(self):
        self.client.post(reverse('core:set_language'), {'lang': 'en'})
        html = self.client.get(reverse('candidate:profile')).content.decode()
        self.assertIn('Binod Kumar Dahal', html)
        self.assertIn('Sajilo Computer Center', html)
        self.assertIn('Send a suggestion', html)

    def test_starter_profile_never_overwrites_admin_edits(self):
        c = ensure_default()
        c.tagline_ne = 'मेरो सम्पादन'
        c.save()
        ensure_default()
        self.assertEqual(Candidate.objects.count(), 1)
        self.assertContains(self.client.get(reverse('candidate:profile')), 'मेरो सम्पादन')

    def test_inactive_profile_redirects_home(self):
        c = ensure_default()
        c.is_active = False
        c.save()
        self.assertRedirects(self.client.get(reverse('candidate:profile')), reverse('core:home'))

    def test_home_links_to_profile_and_discloses_the_initiative(self):
        html = self.client.get('/').content.decode()
        self.assertIn(reverse('candidate:profile'), html)
        self.assertIn('एक पहल', html)

    def test_site_discloses_who_runs_it_and_is_not_official(self):
        html = self.client.get('/about/').content.decode()
        self.assertIn('आधिकारिक सरकारी वेबसाइट होइन', html)
        self.assertNotIn('गैर-दलीय', html)
        self.assertNotIn('non-partisan', html.lower())

    def test_site_logo_is_used(self):
        html = self.client.get('/').content.decode()
        self.assertIn('images/logo.svg', html)
        self.assertNotIn('site-logo.png', html)
        self.assertEqual(self.client.get('/static/images/logo.svg').status_code, 200)


class SuggestionTests(BaseTestCase):
    def send(self, **over):
        data = {'kind': 'SUGGESTION', 'message': 'Please repair the school road before the monsoon.'}
        data.update(over)
        return self.client.post(reverse('candidate:profile'), data)

    def test_anyone_can_send_without_name_or_contact(self):
        r = self.send()
        self.assertEqual(r.status_code, 302)
        s = Suggestion.objects.get()
        self.assertEqual(s.kind, 'SUGGESTION')
        self.assertEqual(s.name, '')
        self.assertFalse(s.is_handled)

    def test_all_kinds_accepted_and_optional_fields_saved(self):
        for kind in ('SUGGESTION', 'FEEDBACK', 'ADVICE', 'SUPPORT'):
            self.send(kind=kind, name='Ram', phone='9801234567', email='r@example.com', tole_text='Naya Basti')
        self.assertEqual(Suggestion.objects.count(), 4)
        self.assertEqual(Suggestion.objects.first().tole_text, 'Naya Basti')

    def test_validation(self):
        r = self.send(message='short')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.send(kind='HACK').status_code, 200)
        self.assertEqual(self.send(phone='abc').status_code, 200)
        self.assertEqual(Suggestion.objects.count(), 0)

    def test_honeypot_and_rate_limit(self):
        self.send(website='http://spam.example')
        self.assertEqual(Suggestion.objects.count(), 0)
        codes = [self.send(message='x' * 3).status_code for _ in range(10)]
        self.assertEqual(codes[-1], 429)

    def test_suggestions_are_never_public(self):
        self.send(message='Private words from a citizen', phone='9801234567', name='Ram')
        for url in ('/', reverse('candidate:profile'), reverse('issues:list'), reverse('core:about')):
            html = self.client.get(url).content.decode()
            self.assertNotIn('Private words from a citizen', html)
            self.assertNotIn('9801234567', html)

    def test_staff_inbox_permissions_and_toggle(self):
        self.send(message='Please build the bridge soon', name='Hari')
        s = Suggestion.objects.get()
        url = reverse('candidate:staff_suggestions')
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.citizen)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(reverse('candidate:staff_suggestion_toggle', args=[s.pk])).status_code, 403)
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(url), 'Please build the bridge soon')
        self.client.post(reverse('candidate:staff_suggestion_toggle', args=[s.pk]))
        s.refresh_from_db()
        self.assertTrue(s.is_handled)
        self.assertNotContains(self.client.get(url), 'Please build the bridge soon')
        self.assertContains(self.client.get(url, {'show': 'all'}), 'Please build the bridge soon')
