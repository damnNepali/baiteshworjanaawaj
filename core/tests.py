from django.core import mail
from django.test import Client
from django.urls import reverse

from .models import FAQ, ContactMessage
from .testing import BaseTestCase


class PublicPagesTests(BaseTestCase):
    def test_public_pages_render(self):
        FAQ.objects.create(question_ne='प्रश्न', question_en='Q', answer_ne='उत्तर', answer_en='A')
        for name in ['core:home', 'core:about', 'core:faq', 'core:privacy', 'core:terms', 'core:contact',
                     'core:statistics', 'issues:list', 'issues:map', 'issues:report', 'issues:track',
                     'representatives:list', 'accounts:login', 'accounts:register']:
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_home_shows_brand_and_tagline(self):
        html = self.client.get('/').content.decode()
        self.assertIn('BAITESHWOR-4 JANAAWAZ', html)
        self.assertIn('समस्या देखाऔँ, समाधान खोजौँ।', html)

    def test_language_switch_persists(self):
        self.client.post(reverse('core:set_language'), {'lang': 'en', 'next': '/about/'})
        html = self.client.get('/about/').content.decode()
        self.assertIn('lang="en"', html)
        self.assertIn('About Janaawaz', html)
        self.client.post(reverse('core:set_language'), {'lang': 'ne'})
        self.assertIn('lang="ne"', self.client.get('/about/').content.decode())

    def test_language_switch_blocks_open_redirect(self):
        r = self.client.post(reverse('core:set_language'), {'lang': 'en', 'next': 'https://evil.example/'})
        self.assertEqual(r['Location'], '/')

    def test_seo_and_pwa_endpoints(self):
        self.assertIn('Sitemap:', self.client.get('/robots.txt').content.decode())
        self.assertIn('Disallow: /admin/', self.client.get('/robots.txt').content.decode())
        self.assertEqual(self.client.get('/sitemap.xml').status_code, 200)
        self.assertEqual(self.client.get('/manifest.json').json()['short_name'], 'JanAawaz')
        self.assertEqual(self.client.get('/sw.js').status_code, 200)

    def test_404_uses_nepali_message(self):
        r = self.client.get('/no-such-page/')
        self.assertEqual(r.status_code, 404)
        self.assertIn('यो पृष्ठ भेटिएन।', r.content.decode())

    def test_500_page_renders(self):
        from django.test import RequestFactory
        from . import views
        r = views.error_500(RequestFactory().get('/'))
        self.assertEqual(r.status_code, 500)

    def test_contact_form_saves_message(self):
        r = self.client.post(reverse('core:contact'), {'name': 'A', 'subject': 'Hi', 'message': 'Hello there'})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_contact_form_is_rate_limited(self):
        codes = [self.client.post(reverse('core:contact'), {'name': 'A', 'subject': 'Hi', 'message': 'x'}).status_code
                 for _ in range(7)]
        self.assertEqual(codes[-1], 429)

    def test_csrf_is_enforced(self):
        c = Client(enforce_csrf_checks=True)
        self.assertEqual(c.post(reverse('issues:report'), {}).status_code, 403)

    def test_referrer_policy_lets_map_tile_servers_see_the_site(self):
        """OpenStreetMap blocks tile requests that carry no Referer, so 'same-origin' must never come back."""
        r = self.client.get('/map/')
        self.assertEqual(r['Referrer-Policy'], 'strict-origin-when-cross-origin')
        self.assertIn('id="map-config"', r.content.decode())
