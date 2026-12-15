from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.utils.decorators import method_decorator

from core.i18n import get_lang, pick
from core.ratelimit import ratelimit

from .forms import LoginForm, ProfileForm, RegisterForm


@method_decorator(ratelimit('login', 30, 600), name='dispatch')
class JanLoginView(LoginView):
    template_name = 'accounts/login.html'
    authentication_form = LoginForm
    redirect_authenticated_user = True


@ratelimit('register', 10, 3600)
def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard:home')
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, pick(get_lang(request), 'खाता सफलतापूर्वक बन्यो। स्वागत छ!', 'Account created. Welcome!'))
        return redirect('dashboard:home')
    return render(request, 'accounts/register.html', {'form': form})


@login_required
def profile(request):
    profile_obj = request.user.profile
    form = ProfileForm(request.POST or None, instance=request.user,
                       initial={'phone': profile_obj.phone, 'language': profile_obj.language})
    if request.method == 'POST' and form.is_valid():
        form.save()
        profile_obj.phone = form.cleaned_data['phone']
        profile_obj.language = form.cleaned_data['language']
        profile_obj.save()
        request.session['lang'] = profile_obj.language
        messages.success(request, pick(get_lang(request), 'प्रोफाइल सुरक्षित भयो।', 'Profile saved.'))
        return redirect('accounts:profile')
    return render(request, 'accounts/profile.html', {'form': form})
