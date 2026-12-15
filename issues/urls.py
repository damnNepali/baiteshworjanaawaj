from django.urls import path

from . import views

app_name = 'issues'

urlpatterns = [
    path('report/', views.report, name='report'),
    path('report/success/<str:code>/', views.report_success, name='report_success'),
    path('track/', views.track, name='track'),
    path('track/<str:code>/', views.track_detail, name='track_detail'),
    path('issues/', views.issue_list, name='list'),
    path('issues/<slug:slug>/', views.issue_detail, name='detail'),
    path('issues/<slug:slug>/qr.svg', views.issue_qr, name='qr'),
    path('issues/<slug:slug>/flag/', views.issue_flag, name='flag'),
    path('map/', views.issue_map, name='map'),
    path('api/map-data/', views.api_map_data, name='api_map_data'),
    path('api/duplicates/', views.api_duplicates, name='api_duplicates'),
    path('api/issues/', views.api_issues, name='api_issues'),
    path('api/issues/<int:pk>/', views.api_issue_detail, name='api_issue_detail'),
    path('api/categories/', views.api_categories, name='api_categories'),
    path('api/statistics/', views.api_statistics, name='api_statistics'),
]
