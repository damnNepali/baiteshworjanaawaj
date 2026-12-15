from django import forms

from core.forms import StyledModelForm

from .models import Argument, Comment


class ArgumentForm(StyledModelForm):
    class Meta:
        model = Argument
        fields = ['side', 'body', 'name', 'role']
        widgets = {'side': forms.HiddenInput(),
                   'body': forms.Textarea(attrs={'rows': 4, 'maxlength': 4000,
                                                 'placeholder': 'आफ्नो कुरा यहाँ लेख्नुहोस्… / Write your view…'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['role'].choices = [('', '— छान्नुहोस् / Choose —')] + list(Argument.Role.choices)

    def clean_body(self):
        body = self.cleaned_data['body'].strip()
        if len(body) < 10:
            raise forms.ValidationError('अलि विस्तारमा लेख्नुहोस् (कम्तीमा १० अक्षर)। / Please write a little more.')
        return body


class CommentForm(StyledModelForm):
    class Meta:
        model = Comment
        fields = ['body', 'name']
        widgets = {'body': forms.Textarea(attrs={'rows': 2, 'maxlength': 1500})}

    def clean_body(self):
        body = self.cleaned_data['body'].strip()
        if len(body) < 2:
            raise forms.ValidationError('प्रतिक्रिया लेख्नुहोस्। / Write a comment.')
        return body
