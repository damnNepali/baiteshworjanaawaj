from django.db.models import Count
from django.db.models.functions import TruncMonth

from .models import Issue, Status


def public_stats():
    """Aggregated, non-personal numbers used on home, statistics and the JSON API."""
    public = Issue.objects.public()
    by_status = {r['status']: r['n'] for r in public.values('status').annotate(n=Count('id'))}
    received = Issue.objects.exclude(status__in=[Status.REJECTED, Status.DUPLICATE]).count()

    categories = list(public.values('category__name_ne', 'category__name_en', 'category__color')
                      .annotate(n=Count('id')).order_by('-n'))
    toles = list(public.values('tole__name_ne', 'tole__name_en').annotate(n=Count('id')).order_by('-n'))
    monthly = list(public.annotate(m=TruncMonth('created_at')).values('m').annotate(n=Count('id')).order_by('m'))[-12:]

    resolved = public.filter(status__in=[Status.RESOLVED, Status.CLOSED], resolved_at__isnull=False,
                             verified_at__isnull=False)
    days = [(i.resolved_at - i.verified_at).total_seconds() / 86400 for i in resolved.only('resolved_at', 'verified_at')]
    avg_days = round(sum(days) / len(days), 1) if days else None

    return {
        'total': received,
        'verified': public.count(),
        'in_progress': by_status.get(Status.IN_PROGRESS, 0),
        'resolved': by_status.get(Status.RESOLVED, 0) + by_status.get(Status.CLOSED, 0),
        'awaiting': by_status.get(Status.VERIFIED, 0) + by_status.get(Status.ACKNOWLEDGED, 0),
        'pending': Issue.objects.pending().count(),
        'avg_resolution_days': avg_days,
        'chart': {
            'categories': {
                'ne': [c['category__name_ne'] for c in categories],
                'en': [c['category__name_en'] for c in categories],
                'values': [c['n'] for c in categories],
                'colors': [c['category__color'] for c in categories],
            },
            'toles': {
                'ne': [t['tole__name_ne'] or 'अन्य' for t in toles],
                'en': [t['tole__name_en'] or t['tole__name_ne'] or 'Other' for t in toles],
                'values': [t['n'] for t in toles],
            },
            'monthly': {
                'labels': [m['m'].strftime('%Y-%m') for m in monthly],
                'values': [m['n'] for m in monthly],
            },
        },
    }
