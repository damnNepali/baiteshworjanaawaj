from datetime import timedelta
from unittest.mock import patch
from decimal import Decimal

from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from core.testing import BaseTestCase

from .hero import hero_media
from .models import (BudgetConcern, BudgetSource, EmergencyContact, Expense, HeroVideo, Idea, JobApplication, JobPost,
                     Project, TrainingApplication, TrainingProgram)
from .templatetags.civic_tags import npr, npr_short


class HeroVideoTests(BaseTestCase):
    def test_home_plays_drone_loop_and_offers_full_film(self):
        HeroVideo.objects.create()
        html = self.client.get(reverse('core:home')).content.decode()
        self.assertIn('hero has-video', html)
        self.assertIn('data-hero-video', html)
        self.assertIn('video/drone.mp4', html)
        self.assertIn('video/drone-480.mp4', html)
        self.assertIn('video/baiteshwor-film.mp4', html)
        self.assertIn('drone-dialog', html)
        self.assertIn('images/village/terraced-hilltop-sm.jpg', html)

    def test_without_own_film_the_watch_button_uses_facebook(self):
        HeroVideo.objects.create(facebook_url='https://www.facebook.com/x/videos/1/')
        with patch('civic.hero._exists', return_value=False):
            media = hero_media()
        self.assertEqual(media['src'], '')
        self.assertIn('facebook.com%2Fx%2Fvideos%2F1', media['watch_embed'])
        self.assertIn('images/village/terraced-hilltop.jpg', media['poster'])

    def test_no_video_anywhere_hides_watch_button(self):
        HeroVideo.objects.create(facebook_url='')
        with patch('civic.hero._exists', return_value=False):
            html = self.client.get(reverse('core:home')).content.decode()
        self.assertNotIn('drone-dialog', html)
        self.assertIn('hero-drift', html)


class EmergencyTests(BaseTestCase):
    def test_only_contacts_with_numbers_are_listed(self):
        EmergencyContact.objects.create(kind='POLICE', name_ne='प्रहरी', phone='100', is_national=True)
        EmergencyContact.objects.create(kind='HOSPITAL', name_ne='नम्बर नभएको अस्पताल', phone='')
        EmergencyContact.objects.create(kind='HOSPITAL', name_ne='बन्द अस्पताल', phone='123', is_active=False)
        html = self.client.get(reverse('civic:emergency')).content.decode()
        self.assertIn('href="tel:100"', html)
        self.assertNotIn('नम्बर नभएको अस्पताल', html)
        self.assertNotIn('बन्द अस्पताल', html)

    def test_tel_link_strips_spaces(self):
        c = EmergencyContact(phone='049-42 0100')
        self.assertEqual(c.tel, '049420100')


class JobTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.job = JobPost.objects.create(title_ne='सहायक', organization='वडा', description='काम',
                                          deadline=timezone.localdate() + timedelta(days=5))

    def test_apply_once_per_phone(self):
        url = reverse('civic:job_detail', args=[self.job.pk])
        data = {'name': 'राम', 'phone': '9800000000', 'education': '+2'}
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(JobApplication.objects.count(), 1)
        r = self.client.post(url, data)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(JobApplication.objects.count(), 1)

    def test_closed_job_has_no_form_and_is_hidden_from_open_list(self):
        self.job.deadline = timezone.localdate() - timedelta(days=1)
        self.job.save()
        r = self.client.get(reverse('civic:job_detail', args=[self.job.pk]))
        self.assertIsNone(r.context['form'])
        self.assertNotContains(self.client.get(reverse('civic:jobs')), 'सहायक')
        self.assertContains(self.client.get(reverse('civic:jobs') + '?show=all'), 'सहायक')

    def test_applicant_phone_never_public(self):
        JobApplication.objects.create(job=self.job, name='सीता', phone='9811111111')
        self.assertNotContains(self.client.get(reverse('civic:job_detail', args=[self.job.pk])), '9811111111')


class TrainingTests(BaseTestCase):
    def test_register_and_seats_left(self):
        p = TrainingProgram.objects.create(track='AI', title_ne='AI तालिम', summary_ne='सिक्ने', seats=2)
        url = reverse('civic:training_detail', args=[p.pk])
        r = self.client.post(url, {'name': 'हरि', 'phone': '9800000001', 'age': 17, 'level': 'SCHOOL',
                                   'preferred_time': 'MORNING', 'device': 'PHONE'})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(TrainingApplication.objects.count(), 1)
        self.assertEqual(p.seats_left, 1)

    def test_age_validation(self):
        p = TrainingProgram.objects.create(track='AI', title_ne='AI तालिम', summary_ne='सिक्ने')
        r = self.client.post(reverse('civic:training_detail', args=[p.pk]),
                             {'name': 'हरि', 'phone': '9800000001', 'age': 5, 'level': 'SCHOOL',
                              'preferred_time': 'MORNING', 'device': 'PHONE'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(TrainingApplication.objects.count(), 0)


class BudgetTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        today = timezone.localdate()
        self.src = BudgetSource.objects.create(fiscal_year='2082/83', level='FEDERAL', title_ne='अनुदान',
                                               amount=Decimal('1000000'))
        self.project = Project.objects.create(fiscal_year='2082/83', title_ne='सडक', source=self.src,
                                              allocated_amount=Decimal('500000'), contractor='ठेकेदार क',
                                              deadline=today - timedelta(days=3), status='IN_PROGRESS', progress=20)
        Expense.objects.create(project=self.project, date=today, description='पेस्की', amount=Decimal('600000'))

    def test_totals_and_flags(self):
        r = self.client.get(reverse('civic:budget'))
        self.assertEqual(r.status_code, 200)
        t = r.context['totals']
        self.assertEqual(t['received'], Decimal('1000000'))
        self.assertEqual(t['allocated'], Decimal('500000'))
        self.assertEqual(t['spent'], Decimal('600000'))
        self.assertEqual(t['flagged'], 1)
        self.assertIn('over_budget', self.project.flags)
        self.assertIn('overdue', self.project.flags)
        self.assertContains(r, 'ठेकेदार क')

    def test_private_projects_hidden(self):
        self.project.is_public = False
        self.project.save()
        self.assertEqual(self.client.get(reverse('civic:project_detail', args=[self.project.pk])).status_code, 404)

    def test_raise_concern_and_publish_answer_without_personal_data(self):
        url = reverse('civic:project_detail', args=[self.project.pk])
        r = self.client.post(url, {'kind': 'QUALITY', 'message': 'ढलान गरेको ठाउँमा चर्किसक्यो, जाँच गर्नुहोस्।',
                                   'name': 'गोप्य नाम', 'phone': '9812345678'})
        self.assertEqual(r.status_code, 302)
        concern = BudgetConcern.objects.get()
        self.assertEqual(concern.project, self.project)
        self.assertNotContains(self.client.get(url), 'चर्किसक्यो')
        concern.status = 'ANSWERED'
        concern.response = 'इन्जिनियर पठाइयो।'
        concern.save()
        self.assertIsNotNone(concern.answered_at)
        html = self.client.get(url).content.decode()
        self.assertIn('इन्जिनियर पठाइयो', html)
        self.assertNotIn('9812345678', html)
        self.assertNotIn('गोप्य नाम', html)

    def test_currency_formatting(self):
        self.assertEqual(npr(Decimal('1234567'), 'en'), 'Rs 12,34,567')
        self.assertEqual(npr(Decimal('1234567'), 'ne'), 'रु. १२,३४,५६७')
        self.assertEqual(npr_short(Decimal('4500000'), 'en'), 'Rs 45 lakh')
        self.assertEqual(npr_short(Decimal('12500000'), 'en'), 'Rs 1.25 crore')


class IdeaTests(BaseTestCase):
    def test_new_idea_waits_for_review(self):
        r = self.client.post(reverse('civic:ideas'), {'topic': 'YOUTH', 'title': 'खेल मैदान',
                                                       'body': 'वडामा युवाका लागि खेल मैदान बनाऔँ।', 'phone': '9800000009'})
        self.assertEqual(r.status_code, 302)
        idea = Idea.objects.get()
        self.assertEqual(idea.status, Idea.Status.PENDING)
        self.assertNotContains(self.client.get(reverse('civic:ideas')), 'खेल मैदान')
        idea.status = Idea.Status.PUBLISHED
        idea.save()
        html = self.client.get(reverse('civic:ideas')).content.decode()
        self.assertIn('खेल मैदान', html)
        self.assertNotIn('9800000009', html)

    def test_support_counts_once_per_visitor(self):
        idea = Idea.objects.create(title='पुस्तकालय', body='वडामा पुस्तकालय चाहियो। धेरै विद्यार्थीलाई फाइदा।',
                                   status=Idea.Status.PUBLISHED)
        url = reverse('civic:idea_support', args=[idea.pk])
        self.client.post(url)
        self.client.post(url)
        idea.refresh_from_db()
        self.assertEqual(idea.supporters, 1)

    def test_cannot_support_pending_idea(self):
        idea = Idea.objects.create(title='x', body='y' * 30)
        self.assertEqual(self.client.post(reverse('civic:idea_support', args=[idea.pk])).status_code, 404)


class SeedAndPagesTests(BaseTestCase):
    def test_seed_and_every_page_renders_in_both_languages(self):
        call_command('seed_civic', stdout=open('/dev/null', 'w'))
        self.assertTrue(EmergencyContact.objects.filter(phone='100', is_active=True).exists())
        self.assertFalse(EmergencyContact.objects.filter(is_active=True, phone='').exists())
        self.assertEqual(TrainingProgram.objects.count(), 6)
        urls = [reverse('core:home'), reverse('civic:emergency'), reverse('civic:jobs'), reverse('civic:training'),
                reverse('civic:budget'), reverse('civic:ideas'),
                reverse('civic:job_detail', args=[JobPost.objects.first().pk]),
                reverse('civic:training_detail', args=[TrainingProgram.objects.first().pk]),
                reverse('civic:project_detail', args=[Project.objects.first().pk])]
        for lang in ('ne', 'en'):
            self.client.post(reverse('core:set_language'), {'lang': lang})
            for url in urls:
                self.assertEqual(self.client.get(url).status_code, 200, f'{lang} {url}')
