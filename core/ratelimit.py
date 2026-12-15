"""Small cache-based rate limiter for POST requests (no extra dependency)."""
from functools import wraps

from django.core.cache import cache
from django.http import HttpResponse, JsonResponse


def client_ip(request):
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    return forwarded.split(',')[0].strip() if forwarded else request.META.get('REMOTE_ADDR', 'unknown')


def ratelimit(name, limit, period):
    """Allow `limit` POSTs per `period` seconds per IP address."""
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.method == 'POST':
                key = f'rl:{name}:{client_ip(request)}'
                cache.add(key, 0, period)
                try:
                    count = cache.incr(key)
                except ValueError:
                    cache.set(key, 1, period)
                    count = 1
                if count > limit:
                    message = 'धेरै प्रयास भयो। केही समयपछि फेरि प्रयास गर्नुहोस्। / Too many attempts. Please try again later.'
                    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                        return JsonResponse({'ok': False, 'errors': {'__all__': [message]}}, status=429)
                    return HttpResponse(message, status=429, content_type='text/plain; charset=utf-8')
            return view(request, *args, **kwargs)
        return wrapper
    return decorator
