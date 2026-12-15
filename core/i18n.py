"""Tiny two-language helper: Nepali (primary) and English."""

DEFAULT_LANG = 'ne'

# code: (nepali, english, tabler icon, tone)
STATUS_META = {
    'SUBMITTED': ('पेश गरिएको', 'Submitted', 'ti-send', 'neutral'),
    'NEEDS_INFO': ('थप जानकारी चाहिएको', 'Needs information', 'ti-help-circle', 'warn'),
    'VERIFIED': ('प्रमाणित', 'Verified', 'ti-rosette-discount-check', 'info'),
    'ACKNOWLEDGED': ('प्रतिक्रिया प्राप्त', 'Acknowledged', 'ti-message-circle', 'violet'),
    'IN_PROGRESS': ('काम भइरहेको', 'In progress', 'ti-tools', 'amber'),
    'RESOLVED': ('समाधान भयो', 'Resolved', 'ti-circle-check', 'success'),
    'CLOSED': ('बन्द (पुष्टि भएको)', 'Closed (confirmed)', 'ti-lock', 'success'),
    'REJECTED': ('अस्वीकृत', 'Rejected', 'ti-circle-x', 'danger'),
    'DUPLICATE': ('दोहोरिएको', 'Duplicate', 'ti-copy', 'muted'),
}

PRIORITY_META = {
    'LOW': ('कम', 'Low', 'ti-arrow-down'),
    'MEDIUM': ('मध्यम', 'Medium', 'ti-minus'),
    'HIGH': ('उच्च', 'High', 'ti-arrow-up'),
    'URGENT': ('अत्यावश्यक', 'Urgent', 'ti-alert-triangle'),
}

MONTHS_NE = ['बैशाख', 'जेठ', 'असार', 'साउन', 'भदौ', 'असोज', 'कार्तिक', 'मंसिर', 'पौष', 'माघ', 'फागुन', 'चैत']
DIGITS_NE = str.maketrans('0123456789', '०१२३४५६७८९')


def pick(lang, ne, en):
    return en if lang == 'en' else ne


def get_lang(request):
    try:
        lang = request.session.get('lang', DEFAULT_LANG)
    except AttributeError:
        lang = DEFAULT_LANG
    return lang if lang in ('ne', 'en') else DEFAULT_LANG
