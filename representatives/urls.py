from django.urls import path

from . import views

app_name = 'representatives'

urlpatterns = [
    path('representatives/', views.public_list, name='list'),
    path('representative/dashboard/', views.dashboard, name='dashboard'),
    path('representative/issues/', views.issues, name='issues'),
    path('representative/issue/<int:pk>/', views.issue_work, name='issue_work'),
    path('representative/responses/', views.my_responses, name='responses'),
    path('representative/response/<int:pk>/edit/', views.edit_response, name='edit_response'),
]
