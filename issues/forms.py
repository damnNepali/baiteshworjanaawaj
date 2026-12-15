import re

from django import forms

from core.forms import StyledForm, StyledModelForm

from .models import Category, ModerationFlag, Priority, Status, Tole

PHONE_RE = re.compile(r'^\+?\d[\d\s-]{6,17}$')


class ReportForm(StyledForm):
    title = forms.CharField(max_length=160, min_length=6, error_messages={
        'required': 'समस्याको शीर्षक लेख्नुहोस्।', 'min_length': 'शीर्षक अलि छोटो भयो।'})
    category = forms.ModelChoiceField(queryset=Category.objects.none(), widget=forms.RadioSelect,
                                      empty_label=None, error_messages={'required': 'वर्ग छान्नुहोस्।'})
    description = forms.CharField(min_length=20, widget=forms.Textarea(attrs={'rows': 6}), error_messages={
        'required': 'समस्याको विवरण लेख्नुहोस्।', 'min_length': 'कम्तीमा २० अक्षर लेख्नुहोस्।'})
    households_affected = forms.IntegerField(required=False, min_value=0, max_value=100000)
    # Place is optional on purpose: not everybody knows the official tole name.
    tole = forms.ModelChoiceField(queryset=Tole.objects.none(), required=False, empty_label='— टोल छान्नुहोस् —')
    tole_text = forms.CharField(max_length=120, required=False)
    address = forms.CharField(max_length=200, required=False)
    reporter_name = forms.CharField(max_length=120, error_messages={'required': 'तपाईंको नाम लेख्नुहोस्।'})
    reporter_phone = forms.CharField(max_length=20, error_messages={'required': 'सम्पर्क फोन नम्बर लेख्नुहोस्।'})
    reporter_email = forms.EmailField(required=False)
    is_anonymous = forms.BooleanField(required=False)
    consent = forms.BooleanField(error_messages={'required': 'सहमति जनाउनुहोस्।'})

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.filter(is_active=True)
        self.fields['tole'].queryset = Tole.objects.filter(ward=4)
        self.fields['category'].widget.attrs.pop('class', None)

    def clean_reporter_phone(self):
        phone = self.cleaned_data['reporter_phone'].strip()
        if not PHONE_RE.match(phone):
            raise forms.ValidationError('मान्य फोन नम्बर लेख्नुहोस्।')
        return phone


class TrackForm(StyledForm):
    code = forms.CharField(max_length=20, label='Tracking code')
    phone = forms.CharField(max_length=20, label='Phone')


class FlagForm(StyledModelForm):
    class Meta:
        model = ModerationFlag
        fields = ['reason', 'description']
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}


class OwnerInfoForm(StyledForm):
    message = forms.CharField(widget=forms.Textarea(attrs={'rows': 4}), min_length=5)


class DisputeForm(StyledForm):
    reason = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), min_length=5)


class ReviewForm(StyledForm):
    ACTIONS = [('verify', 'Verify'), ('needs_info', 'Request information'), ('reject', 'Reject'),
               ('duplicate', 'Merge as duplicate'), ('priority', 'Change priority'), ('status', 'Change status'),
               ('note', 'Save internal note')]
    action = forms.ChoiceField(choices=ACTIONS)
    message = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}))
    priority = forms.ChoiceField(choices=Priority.choices, required=False)
    status = forms.ChoiceField(choices=Status.choices, required=False)
    duplicate_code = forms.CharField(required=False, max_length=20)

    def clean(self):
        data = super().clean()
        action = data.get('action')
        if action in ('needs_info', 'reject') and not data.get('message', '').strip():
            self.add_error('message', 'कारण/सन्देश लेख्नुहोस्। / A message is required.')
        if action == 'status' and not data.get('status'):
            self.add_error('status', 'Choose a status.')
        if action == 'duplicate':
            from .models import Issue
            code = (data.get('duplicate_code') or '').strip().upper()
            original = Issue.objects.filter(tracking_code=code).first()
            if not original:
                self.add_error('duplicate_code', 'No issue with this tracking code.')
            data['original'] = original
        return data


class ProgressUpdateForm(StyledForm):
    title = forms.CharField(max_length=160)
    description = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}))
    new_status = forms.ChoiceField(required=False, choices=[('', '— no status change —'),
                                                            (Status.IN_PROGRESS, 'In progress'),
                                                            (Status.RESOLVED, 'Resolved (needs "after" media)')])
    stage = forms.ChoiceField(choices=[('EVIDENCE', 'Progress evidence'), ('BEFORE', 'Before'), ('AFTER', 'After (resolution)')],
                              initial='EVIDENCE')
    media = forms.FileField(required=False, widget=forms.FileInput(attrs={'accept': 'image/*,video/*'}))
