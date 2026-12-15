"""Resolve what plays at the top of the home page."""
from pathlib import Path
from urllib.parse import quote

from django.conf import settings
from django.templatetags.static import static

from .models import DEFAULT_FACEBOOK_VIDEO, HeroVideo

# Files shipped in static/video/ (made from the drone film). An upload in the admin takes priority.
STATIC_VIDEO = 'video/drone.mp4'            # 720p silent loop for desktop
STATIC_VIDEO_SMALL = 'video/drone-480.mp4'  # 480p silent loop for phones
STATIC_POSTER = 'video/drone-poster.jpg'
STATIC_FILM = 'video/baiteshwor-film.mp4'   # full film with sound for the "Watch" button
FALLBACK_POSTER = 'images/village/terraced-hilltop.jpg'


def _exists(path):
    return Path(settings.BASE_DIR, 'static', path).exists()


def facebook_embed(url):
    return f'https://www.facebook.com/plugins/video.php?href={quote(url, safe="")}&show_text=false&width=1280&height=720&autoplay=true'


def hero_media():
    """src / src_small: silent looping background video (empty when none).
    poster: still shown before the video loads, or as a slowly drifting background when there is no video.
    film: our own copy of the film with sound; otherwise the Facebook player is used for "Watch".
    Facebook never autoplays inside other sites, so it is never the background."""
    hero = HeroVideo.current()
    src = src_small = ''
    if hero and hero.video:
        src = hero.video.url
    elif _exists(STATIC_VIDEO):
        src = static(STATIC_VIDEO)
        src_small = static(STATIC_VIDEO_SMALL) if _exists(STATIC_VIDEO_SMALL) else ''
    if hero and hero.poster:
        poster = hero.poster.url
    else:
        poster = static(STATIC_POSTER if _exists(STATIC_POSTER) else FALLBACK_POSTER)
    fb = (hero.facebook_url if hero else DEFAULT_FACEBOOK_VIDEO) or ''
    film = static(STATIC_FILM) if _exists(STATIC_FILM) else ''
    return {'src': src, 'src_small': src_small, 'poster': poster, 'facebook_url': fb, 'film': film,
            'watch_embed': facebook_embed(fb) if fb and not film else ''}
