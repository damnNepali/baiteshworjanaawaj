from django.urls import path

from . import views

app_name = 'civic'

urlpatterns = [
    path('emergency/', views.emergency, name='emergency'),
    path('jobs/', views.jobs, name='jobs'),
    path('jobs/<int:pk>/', views.job_detail, name='job_detail'),
    path('training/', views.training, name='training'),
    path('training/<int:pk>/', views.training_detail, name='training_detail'),
    path('budget/', views.budget, name='budget'),
    path('budget/project/<int:pk>/', views.project_detail, name='project_detail'),
    path('ideas/', views.ideas, name='ideas'),
    path('ideas/<int:pk>/support/', views.idea_support, name='idea_support'),
]
