from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from core.forms import StyledFormMixin

User = get_user_model()


class LoginForm(StyledFormMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()


class RegisterForm(StyledFormMixin, UserCreationForm):
    first_name = forms.CharField(max_length=60, label='Full name')
    email = forms.EmailField(required=False)
    phone = forms.CharField(max_length=20, required=False)

    class Meta:
        model = User
        fields = ('username', 'first_name', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if email and User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('यो इमेल पहिले नै दर्ता छ। / This email is already registered.')
        return email

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            user.profile.phone = self.cleaned_data.get('phone', '')
            user.profile.save()
        return user


class ProfileForm(StyledFormMixin, forms.ModelForm):
    phone = forms.CharField(max_length=20, required=False)
    language = forms.ChoiceField(choices=[('ne', 'नेपाली'), ('en', 'English')])

    class Meta:
        model = User
        fields = ('first_name', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
