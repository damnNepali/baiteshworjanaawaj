from django.conf import settings

from .i18n import STATUS_META, get_lang


def site(request):
    unread = 0
    user = getattr(request, 'user', None)
    if user is not None and user.is_authenticated:
        unread = user.notifications.filter(is_read=False).count()
    is_rep = False
    if user is not None and user.is_authenticated:
        rep = getattr(user, 'representative', None)
        is_rep = bool(rep and rep.verified)
    return {
        'LANG': get_lang(request),
        'SITE_URL': settings.SITE_URL,
        'WARD': settings.WARD_DEFAULTS,
        'MAP_EMBED_URL': settings.MAP_EMBED_URL,
        'MAP_CFG': {'tileUrl': settings.MAP_TILE_URL, 'attribution': settings.MAP_TILE_ATTRIBUTION},
        'STATUS_META': STATUS_META,
        'unread_count': unread,
        'is_rep': is_rep,
        'canonical_url': request.build_absolute_uri(request.path) if hasattr(request, 'build_absolute_uri') else '',
    }
