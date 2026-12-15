from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path(
        'service-centres/',
        views.service_centres,
        name='service_centres'
    ),
]