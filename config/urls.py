from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve
import os

admin.site.site_header = 'BAITESHWOR-4 JANAAWAZ'
admin.site.site_title = 'JanAawaz Admin'
admin.site.index_title = 'प्रशासन / Administration'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('', include('core.urls')),
    path('', include('issues.urls')),
    path('', include('dashboard.urls')),
    path('', include('representatives.urls')),
    path('', include('candidate.urls')),
    path('', include('civic.urls')),
    path('', include('debate.urls')),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
elif os.getenv('SERVE_MEDIA', '').lower() in ('1', 'true', 'yes'):
    # Shared hosting (cPanel/Passenger) has no separate media server.
    urlpatterns += [re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT})]

handler403 = 'core.views.error_403'
handler404 = 'core.views.error_404'
handler500 = 'core.views.error_500'
