from django.contrib.auth import get_user_model
from django.urls import reverse

from core.testing import BaseTestCase

User = get_user_model()


class AccountTests(BaseTestCase):
    def test_registration_creates_user_profile_and_logs_in(self):
        r = self.client.post(reverse('accounts:register'), {
            'username': 'newuser', 'first_name': 'New User', 'email': 'new@example.com', 'phone': '9811111111',
            'password1': 'S0me-strong-pass', 'password2': 'S0me-strong-pass'})
        self.assertRedirects(r, reverse('dashboard:home'))
        user = User.objects.get(username='newuser')
        self.assertEqual(user.profile.phone, '9811111111')
        self.assertEqual(self.client.get(reverse('dashboard:home')).status_code, 200)

    def test_registration_rejects_weak_password_and_duplicate_email(self):
        r = self.client.post(reverse('accounts:register'), {
            'username': 'x', 'first_name': 'X', 'email': 'c@example.com', 'password1': '12345678', 'password2': '12345678'})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(username='x').exists())

    def test_login_and_logout(self):
        r = self.client.post(reverse('accounts:login'), {'username': 'citizen', 'password': 'pass12345'})
        self.assertRedirects(r, reverse('dashboard:home'))
        self.client.post(reverse('accounts:logout'))
        self.assertEqual(self.client.get(reverse('dashboard:home')).status_code, 302)

    def test_bad_login_shows_error(self):
        r = self.client.post(reverse('accounts:login'), {'username': 'citizen', 'password': 'wrong'})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'errorlist')

    def test_login_requires_no_open_redirect(self):
        r = self.client.post(reverse('accounts:login') + '?next=https://evil.example/',
                             {'username': 'citizen', 'password': 'pass12345'})
        self.assertNotIn('evil.example', r['Location'])

    def test_profile_update_sets_language(self):
        self.client.force_login(self.citizen)
        self.client.post(reverse('accounts:profile'), {'first_name': 'Sita', 'email': 'c@example.com',
                                                       'phone': '9822222222', 'language': 'en'})
        self.citizen.profile.refresh_from_db()
        self.assertEqual(self.citizen.profile.language, 'en')
        self.assertIn('lang="en"', self.client.get('/').content.decode())

    def test_login_is_rate_limited(self):
        codes = [self.client.post(reverse('accounts:login'), {'username': 'citizen', 'password': 'bad'}).status_code
                 for _ in range(32)]
        self.assertEqual(codes[-1], 429)
