from django.urls import path

from . import views

app_name = 'dashboard'

urlpatterns = [
    path('dashboard/', views.home, name='home'),
    path('dashboard/my-reports/', views.my_reports, name='my_reports'),
    path('dashboard/my-report/<int:pk>/', views.my_report, name='my_report'),
    path('dashboard/notifications/', views.notifications, name='notifications'),
    path('staff/', views.staff_home, name='staff_home'),
    path('staff/queue/', views.staff_queue, name='staff_queue'),
    path('staff/review/<int:pk>/', views.staff_review, name='staff_review'),
    path('staff/flags/', views.staff_flags, name='staff_flags'),
    path('staff/flags/<int:pk>/resolve/', views.staff_flag_resolve, name='staff_flag_resolve'),
    path('staff/audit/', views.staff_audit, name='staff_audit'),
    path('staff/card/<int:pk>/', views.staff_card, name='staff_card'),
]
