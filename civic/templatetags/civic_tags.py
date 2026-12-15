from decimal import Decimal, InvalidOperation

from django import template

from core.i18n import DIGITS_NE

register = template.Library()


def _group(n):
    """South Asian digit grouping: 12,34,56,789."""
    s = str(n)
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ','.join(parts + [tail])


def _dec(value):
    try:
        return Decimal(value or 0)
    except (InvalidOperation, TypeError, ValueError):
        return Decimal('0')


@register.filter
def npr(value, lang='ne'):
    """रु. १२,३४,५६७  /  Rs 12,34,567"""
    amount = _dec(value)
    sign = '-' if amount < 0 else ''
    text = sign + _group(int(abs(amount).quantize(Decimal('1'))))
    return f'Rs {text}' if lang == 'en' else f'रु. {text.translate(DIGITS_NE)}'


@register.filter
def npr_short(value, lang='ne'):
    """रु. १२.५ लाख / रु. १.२ करोड"""
    amount = _dec(value)
    for size, ne, en in ((Decimal('10000000'), 'करोड', 'crore'), (Decimal('100000'), 'लाख', 'lakh')):
        if abs(amount) >= size:
            num = f'{amount / size:.2f}'.rstrip('0').rstrip('.')
            return f'Rs {num} {en}' if lang == 'en' else f'रु. {num.translate(DIGITS_NE)} {ne}'
    return npr(amount, lang)


@register.filter
def choice_part(label, lang='ne'):
    """'नेपाली / English' choice labels -> the part for the active language."""
    ne, sep, en = str(label).partition(' / ')
    return en if (lang == 'en' and sep) else ne


@register.filter
def clamp100(value):
    try:
        return max(0, min(int(value), 100))
    except (TypeError, ValueError):
        return 0
