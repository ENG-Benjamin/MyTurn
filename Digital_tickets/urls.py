
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    path('service-centres/', views.service_centres, name='service_centres'),

    path('login/', views.login_view, name='login'),

    path('signup/', views.signup, name='signup'),

    path('dashboard/', views.dashboard, name='dashboard'),

    path('get-ticket/', views.get_ticket, name='get_ticket'),

    path('digital-ticket/', views.digital_ticket, name='digital_ticket'),

    path('track-queue/', views.track_queue, name='track_queue'),

    path('ticket-history/', views.ticket_history, name='ticket_history'),

    path('notifications/', views.notifications, name='notifications'),


    path(
        '',
        views.home,
        name='home'
    ),

    path(
        'login/',
        views.login_view,
        name='login'
    ),

    path(
        'logout/',
        views.logout_view,
        name='logout'
    ),

    path(
        'signup/',
        views.signup,
        name='signup'
    ),

    path(
        'dashboard/',
        views.dashboard,
        name='dashboard'
    ),

    path(
        'service-centres/',
        views.service_centres,
        name='service_centres'
    ),


]
