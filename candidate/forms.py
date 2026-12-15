import re

from django import forms

from core.forms import StyledModelForm

from .models import Suggestion

PHONE_RE = re.compile(r'^\+?\d[\d\s-]{6,17}$')


class SuggestionForm(StyledModelForm):
    class Meta:
        model = Suggestion
        fields = ['kind', 'message', 'name', 'phone', 'email', 'tole_text']
        widgets = {'message': forms.Textarea(attrs={'rows': 5}), 'kind': forms.RadioSelect}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['message'].error_messages = {'required': 'सन्देश लेख्नुहोस्।'}
        self.fields['kind'].initial = Suggestion.Kind.SUGGESTION
        self.fields['kind'].choices = Suggestion.Kind.choices

    def clean_message(self):
        message = self.cleaned_data['message'].strip()
        if len(message) < 10:
            raise forms.ValidationError('सन्देश अलि छोटो भयो (कम्तीमा १० अक्षर)।')
        return message

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        if phone and not PHONE_RE.match(phone):
            raise forms.ValidationError('मान्य फोन नम्बर लेख्नुहोस्।')
        return phone
