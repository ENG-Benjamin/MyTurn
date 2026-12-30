from django.urls import path
from django.contrib.auth import views as auth_views
from . import views


urlpatterns = [

    path('', views.home, name='home'),

    path('service-centres/', views.service_centres, name='service_centres'),

    path('services/', views.services, name='services'),
    path('services/<int:service_id>/', views.service_detail, name='service_detail'),

    path('login/', views.login_view, name='login'),

    path('password-reset/', auth_views.PasswordResetView.as_view(template_name='registration/password_reset_form1.html', email_template_name='registration/password_reset_email.html', subject_template_name='registration/password_reset_subject.txt'), name='password_reset'),
    path('password-reset/sent/', auth_views.PasswordResetDoneView.as_view(template_name='registration/password_reset_done.html'), name='password_reset_done'),
    path('password-reset/<uidb64>/<token>/',views.PasswordResetConfirmEmailView.as_view( template_name='registration/password_reset_confirm.html'),name='password_reset_confirm'),   
    path('password-reset/complete/', auth_views.PasswordResetCompleteView.as_view(template_name='registration/password_reset_complete.html'), name='password_reset_complete'),

    path('logout/', views.logout_view, name='logout'),

    path('signup/', views.signup, name='signup'),

    path('dashboard/', views.dashboard, name='dashboard'),

    path('profile/', views.profile, name='profile'),

    path('get-ticket/', views.get_ticket, name='get_ticket'),

    path('digital-ticket/', views.digital_ticket, name='digital_ticket'),

    path('ticket/<int:ticket_id>/cancel/', views.cancel_ticket, name='cancel_ticket'),

    path('track-queue/', views.track_queue, name='track_queue'),

    path('ticket-history/', views.ticket_history, name='ticket_history'),

    path('notifications/', views.notifications, name='notifications'),

    path(
        'service-provider-dashboard/',
        views.provider_dashboard,
        name='provider_dashboard'
    ),

    path(
        'admin-dashboard/',
        views.admin_dashboard,
        name='admin_dashboard'
    ),
    path(
    'admin-dashboard/providers/',
    views.provider_management,
    name='provider_management'
    ),

    path('admin-dashboard/reports/', views.admin_reports, name='admin_reports'),

]
