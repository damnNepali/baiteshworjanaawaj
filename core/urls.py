from django.contrib.sitemaps.views import sitemap
from django.urls import path

from . import views
from .sitemaps import IssueSitemap, StaticSitemap

app_name = 'core'

urlpatterns = [
    path('', views.home, name='home'),
    path('statistics/', views.statistics, name='statistics'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('faq/', views.faq, name='faq'),
    path('privacy/', views.privacy, name='privacy'),
    path('terms/', views.terms, name='terms'),
    path('language/', views.set_language, name='set_language'),
    path('robots.txt', views.robots_txt, name='robots'),
    path('manifest.json', views.manifest, name='manifest'),
    path('sw.js', views.service_worker, name='sw'),
    path('sitemap.xml', sitemap, {'sitemaps': {'static': StaticSitemap, 'issues': IssueSitemap}}, name='sitemap'),
]
