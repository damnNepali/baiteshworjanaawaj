from django import forms

from candidate.forms import PHONE_RE
from core.forms import StyledModelForm

from .models import BudgetConcern, Idea, JobApplication, TrainingApplication


def _clean_phone(value, required):
    phone = (value or '').strip()
    if required and not phone:
        raise forms.ValidationError('फोन नम्बर लेख्नुहोस्। / Enter a phone number.')
    if phone and not PHONE_RE.match(phone):
        raise forms.ValidationError('मान्य फोन नम्बर लेख्नुहोस्। / Enter a valid phone number.')
    return phone


class JobApplicationForm(StyledModelForm):
    class Meta:
        model = JobApplication
        fields = ['name', 'phone', 'email', 'tole_text', 'education', 'experience', 'cv']
        widgets = {'experience': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, job=None, **kwargs):
        self.job = job
        super().__init__(*args, **kwargs)

    def clean_phone(self):
        phone = _clean_phone(self.cleaned_data.get('phone'), True)
        if self.job and JobApplication.objects.filter(job=self.job, phone=phone).exists():
            raise forms.ValidationError('यो नम्बरबाट पहिले नै आवेदन परिसकेको छ। / You have already applied with this number.')
        return phone


class TrainingApplicationForm(StyledModelForm):
    class Meta:
        model = TrainingApplication
        fields = ['name', 'phone', 'email', 'age', 'level', 'institution', 'tole_text', 'preferred_time', 'device', 'goal']
        widgets = {'goal': forms.Textarea(attrs={'rows': 3}), 'age': forms.NumberInput(attrs={'min': 12, 'max': 70})}

    def __init__(self, *args, program=None, **kwargs):
        self.program = program
        super().__init__(*args, **kwargs)

    def clean_phone(self):
        phone = _clean_phone(self.cleaned_data.get('phone'), True)
        if self.program and TrainingApplication.objects.filter(program=self.program, phone=phone).exists():
            raise forms.ValidationError('यो नम्बरबाट पहिले नै आवेदन परिसकेको छ। / You have already applied with this number.')
        return phone

    def clean_age(self):
        age = self.cleaned_data.get('age')
        if age is not None and not 12 <= age <= 70:
            raise forms.ValidationError('उमेर १२ देखि ७० बीच हुनुपर्छ। / Age must be between 12 and 70.')
        return age


class BudgetConcernForm(StyledModelForm):
    class Meta:
        model = BudgetConcern
        fields = ['kind', 'message', 'evidence', 'name', 'phone']
        widgets = {'message': forms.Textarea(attrs={'rows': 4})}

    def clean_message(self):
        message = self.cleaned_data['message'].strip()
        if len(message) < 15:
            raise forms.ValidationError('अलि विस्तारमा लेख्नुहोस् (कम्तीमा १५ अक्षर)। / Please write a little more.')
        return message

    def clean_phone(self):
        return _clean_phone(self.cleaned_data.get('phone'), False)


class IdeaForm(StyledModelForm):
    class Meta:
        model = Idea
        fields = ['topic', 'title', 'body', 'name', 'tole_text', 'phone']
        widgets = {'body': forms.Textarea(attrs={'rows': 4})}

    def clean_body(self):
        body = self.cleaned_data['body'].strip()
        if len(body) < 20:
            raise forms.ValidationError('सुझाव अलि विस्तारमा लेख्नुहोस् (कम्तीमा २० अक्षर)। / Please explain a little more.')
        return body

    def clean_phone(self):
        return _clean_phone(self.cleaned_data.get('phone'), False)
