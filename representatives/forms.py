from django import forms

from core.forms import StyledModelForm

from .models import RepresentativeResponse


class ResponseForm(StyledModelForm):
    class Meta:
        model = RepresentativeResponse
        fields = ['response', 'proposed_action', 'expected_timeline']
        widgets = {
            'response': forms.Textarea(attrs={'rows': 4}),
            'proposed_action': forms.Textarea(attrs={'rows': 3}),
        }
