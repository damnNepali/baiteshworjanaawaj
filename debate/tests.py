from django.core.cache import cache
from django.test import Client, TestCase

from .models import AUTO_HIDE_REPORTS, Argument, Topic, Vote


class DebateTests(TestCase):
    def setUp(self):
        cache.clear()
        self.topic = Topic.objects.create(slug='t', title='T', summary='S', question='Q?')
        self.url = self.topic.get_absolute_url()

    def test_vote_can_be_changed_without_login(self):
        self.client.post(f'{self.url}vote/', {'choice': 'FOR'})
        self.client.post(f'{self.url}vote/', {'choice': 'AGAINST'})
        self.assertEqual(Vote.objects.count(), 1)
        self.assertEqual(Vote.objects.get().choice, 'AGAINST')

    def test_post_argument_on_each_side(self):
        self.client.post(self.url, {'side': 'FOR', 'body': 'नाम परिवर्तन ठीक हो किनभने...'})
        self.client.post(self.url, {'side': 'AGAINST', 'body': 'नाम परिवर्तन गलत हो किनभने...'})
        self.assertEqual(set(Argument.objects.values_list('side', flat=True)), {'FOR', 'AGAINST'})
        page = self.client.get(self.url)
        self.assertContains(page, 'नाम परिवर्तन ठीक हो')

    def test_like_toggles(self):
        arg = Argument.objects.create(topic=self.topic, side='FOR', body='x' * 20, voter='a')
        ajax = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}
        self.assertEqual(self.client.post(f'/bahas/arg/{arg.pk}/like/', **ajax).json()['likes'], 1)
        self.assertEqual(self.client.post(f'/bahas/arg/{arg.pk}/like/', **ajax).json()['likes'], 0)

    def test_only_author_can_delete(self):
        self.client.post(self.url, {'side': 'FOR', 'body': 'मेरो आफ्नै विचार यहाँ छ'})
        arg = Argument.objects.get()
        Client().post(f'/bahas/arg/{arg.pk}/delete/')
        self.assertTrue(Argument.objects.filter(pk=arg.pk).exists())
        self.client.post(f'/bahas/arg/{arg.pk}/delete/')
        self.assertFalse(Argument.objects.filter(pk=arg.pk).exists())

    def test_reports_auto_hide(self):
        arg = Argument.objects.create(topic=self.topic, side='FOR', body='x' * 20, voter='a')
        for _ in range(AUTO_HIDE_REPORTS):
            Client().post(f'/bahas/arg/{arg.pk}/report/')
        arg.refresh_from_db()
        self.assertTrue(arg.is_hidden)
