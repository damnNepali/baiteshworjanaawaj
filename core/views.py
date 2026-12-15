from django.conf import settings
from django.contrib import messages
from django.db.models import Count, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from core.forms import ContactForm
from core.i18n import get_lang, pick
from core.models import FAQ
from core.ratelimit import ratelimit
from candidate.defaults import get_candidate
from civic.gallery import VILLAGE_PHOTOS
from debate.models import Topic
from civic.hero import hero_media
from civic.models import EmergencyContact, JobPost, TrainingProgram
from issues.models import Category, Issue, Tole
from issues.stats import public_stats


def home(request):
    stats = public_stats()
    categories = Category.objects.filter(is_active=True).annotate(
        n=Count('issues', filter=Q(issues__is_public=True, issues__status__in=[
            'VERIFIED', 'ACKNOWLEDGED', 'IN_PROGRESS', 'RESOLVED', 'CLOSED'])))
    latest = (Issue.objects.public().select_related('category', 'tole').prefetch_related('media')[:6])
    return render(request, 'home/index.html', {
        'stats': stats, 'categories': categories, 'latest': latest,
        'has_demo': Issue.objects.public().filter(is_demo=True).exists(),
        'candidate': get_candidate(),
        'hero_media': hero_media(),
        'village_photos': VILLAGE_PHOTOS,
        'toles': Tole.objects.filter(ward=settings.WARD_DEFAULTS['ward']).annotate(
            n=Count('issues', filter=Q(issues__is_public=True, issues__status__in=[
                'VERIFIED', 'ACKNOWLEDGED', 'IN_PROGRESS', 'RESOLVED', 'CLOSED']))),
        'quick_numbers': EmergencyContact.objects.filter(is_active=True, is_national=True).exclude(phone='')[:4],
        'latest_jobs': [j for j in JobPost.objects.filter(is_active=True)[:12] if j.is_open][:3],
        'trainings': TrainingProgram.objects.filter(is_open=True)[:6],
        'debate': Topic.objects.filter(is_published=True, is_open=True).first(),
    })


def statistics(request):
    return render(request, 'pages/statistics.html', {'stats': public_stats()})


def about(request):
    return render(request, 'pages/about.html')


def faq(request):
    return render(request, 'pages/faq.html', {'faqs': FAQ.objects.filter(is_active=True)})


def privacy(request):
    return render(request, 'pages/privacy.html')


def terms(request):
    return render(request, 'pages/terms.html')


@ratelimit('contact', 5, 3600)
def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, pick(get_lang(request), 'तपाईंको सन्देश प्राप्त भयो। धन्यवाद!',
                                       'Your message was received. Thank you!'))
        return redirect('core:contact')
    return render(request, 'pages/contact.html', {'form': form})


@require_POST
def set_language(request):
    lang = request.POST.get('lang')
    if lang in ('ne', 'en'):
        request.session['lang'] = lang
    nxt = request.POST.get('next', '/')
    if not url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        nxt = '/'
    return redirect(nxt)


def robots_txt(request):
    body = ('User-agent: *\nDisallow: /admin/\nDisallow: /staff/\nDisallow: /dashboard/\n'
            'Disallow: /representative/\nDisallow: /track/\n'
            f'Sitemap: {request.build_absolute_uri("/sitemap.xml")}\n')
    return HttpResponse(body, content_type='text/plain')


def manifest(request):
    return JsonResponse({
        'name': 'BAITESHWOR-4 JANAAWAZ', 'short_name': 'JanAawaz',
        'description': 'समस्या देखाऔँ, समाधान खोजौँ।', 'start_url': '/', 'display': 'standalone',
        'background_color': '#F7F8FC', 'theme_color': '#1E2A5A', 'lang': 'ne',
        'icons': [
            {'src': '/static/images/icon-192.png', 'sizes': '192x192', 'type': 'image/png'},
            {'src': '/static/images/icon-512.png', 'sizes': '512x512', 'type': 'image/png'},
        ],
    }, content_type='application/manifest+json')


def service_worker(request):
    """Stub for a future PWA. Offline support is not required in version 1."""
    js = ("// JanAawaz service worker (stub). Add caching here when offline support is needed.\n"
          "self.addEventListener('install', () => self.skipWaiting());\n"
          "self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));\n")
    return HttpResponse(js, content_type='application/javascript')


def error_403(request, exception=None):
    return render(request, 'errors/403.html', status=403)


def error_404(request, exception=None):
    return render(request, 'errors/404.html', status=404)


def error_500(request):
    return render(request, 'errors/500.html', status=500)
