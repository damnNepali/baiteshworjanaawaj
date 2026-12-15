from django.urls import path

from . import views

app_name = 'candidate'

urlpatterns = [
    path('candidate/', views.profile, name='profile'),
    path('staff/suggestions/', views.staff_suggestions, name='staff_suggestions'),
    path('staff/suggestions/<int:pk>/toggle/', views.staff_suggestion_toggle, name='staff_suggestion_toggle'),
]
