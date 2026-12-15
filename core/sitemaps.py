from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from issues.models import Issue


class StaticSitemap(Sitemap):
    priority = 0.6

    def items(self):
        return ['core:home', 'issues:report', 'issues:list', 'issues:map', 'core:statistics',
                'core:about', 'candidate:profile', 'civic:emergency', 'civic:jobs', 'civic:training',
                'civic:budget', 'civic:ideas', 'core:contact', 'core:faq', 'core:privacy', 'core:terms']

    def location(self, item):
        return reverse(item)


class IssueSitemap(Sitemap):
    changefreq = 'weekly'
    priority = 0.8

    def items(self):
        return Issue.objects.public().order_by('-updated_at')

    def lastmod(self, obj):
        return obj.updated_at
