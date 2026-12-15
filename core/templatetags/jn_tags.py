from datetime import date, datetime

from django import template
from django.utils import timezone
from django.utils.safestring import mark_safe

from core.i18n import DIGITS_NE, MONTHS_NE, PRIORITY_META, STATUS_META

register = template.Library()


@register.simple_tag(takes_context=True)
def trx(context, ne, en):
    """{% trx 'नेपाली' 'English' %} -> text in the active language."""
    return en if context.get('LANG') == 'en' else ne


@register.simple_tag(takes_context=True)
def trxh(context, ne, en):
    """Like trx, but the (hard-coded, trusted) template text may contain HTML links."""
    return mark_safe(en if context.get('LANG') == 'en' else ne)


@register.simple_tag(takes_context=True)
def bi(context, obj, field):
    """Bilingual model field: name_ne/name_en, title/title_en ..."""
    lang = context.get('LANG', 'ne')
    order = ([f'{field}_en', f'{field}_ne', field] if lang == 'en'
             else [f'{field}_ne', field, f'{field}_en'])
    for name in order:
        value = getattr(obj, name, None)
        if value:
            return value
    return ''


@register.simple_tag(takes_context=True)
def place(context, issue):
    """Tole name (listed or typed by the reporter) in the active language."""
    return issue.place_label(context.get('LANG', 'ne'))


@register.simple_tag(takes_context=True)
def qs(context, **kwargs):
    """Rebuild the query string with changes: {% qs page=2 %}"""
    params = context['request'].GET.copy()
    for key, value in kwargs.items():
        if value in (None, ''):
            params.pop(key, None)
        else:
            params[key] = value
    return params.urlencode()


@register.filter
def status_label(code, lang='ne'):
    meta = STATUS_META.get(code)
    return (meta[1] if lang == 'en' else meta[0]) if meta else code


@register.filter
def status_icon(code):
    return STATUS_META.get(code, ('', '', 'ti-point', ''))[2]


@register.filter
def status_tone(code):
    return STATUS_META.get(code, ('', '', '', 'neutral'))[3]


@register.filter
def priority_label(code, lang='ne'):
    meta = PRIORITY_META.get(code)
    return (meta[1] if lang == 'en' else meta[0]) if meta else code


@register.filter
def priority_icon(code):
    return PRIORITY_META.get(code, ('', '', 'ti-minus'))[2]


def _to_date(value):
    if isinstance(value, datetime):
        return timezone.localtime(value).date() if timezone.is_aware(value) else value.date()
    return value if isinstance(value, date) else None


@register.filter
def jdate(value, lang='ne'):
    """Nepali: बि.सं. date in Devanagari digits. English: 30 Sep 2026."""
    d = _to_date(value)
    if not d:
        return ''
    if lang == 'en':
        return d.strftime('%d %b %Y').lstrip('0')
    try:
        import nepali_datetime
        bs = nepali_datetime.date.from_datetime_date(d)
        return f'{bs.day} {MONTHS_NE[bs.month - 1]} {bs.year}'.translate(DIGITS_NE)
    except Exception:
        return d.strftime('%Y-%m-%d').translate(DIGITS_NE)


@register.filter
def jnum(value, lang='ne'):
    text = str(value)
    return text.translate(DIGITS_NE) if lang != 'en' else text


@register.filter
def get_item(mapping, key):
    try:
        return mapping.get(key)
    except AttributeError:
        return None
