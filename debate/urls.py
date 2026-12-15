from django.urls import path

from . import views

app_name = 'debate'

urlpatterns = [
    path('bahas/', views.topic_list, name='list'),
    path('bahas/<slug:slug>/', views.topic_detail, name='topic'),
    path('bahas/<slug:slug>/vote/', views.vote, name='vote'),
    path('bahas/arg/<int:pk>/like/', views.like, name='like'),
    path('bahas/arg/<int:pk>/comment/', views.comment, name='comment'),
    path('bahas/<str:kind>/<int:pk>/report/', views.report, name='report'),
    path('bahas/<str:kind>/<int:pk>/delete/', views.delete, name='delete'),
]
