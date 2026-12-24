from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    CustomUser,
    ServiceCentre,
    ProviderAssignment,
    Ticket
)

from .forms import CustomUserCreationForm, CustomUserChangeForm


# Custom User Administration
@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):

    form = CustomUserChangeForm
    add_form = CustomUserCreationForm

    list_display = (
        'username',
        'email',
        'phone_number',
        'role',
        'is_staff',
        'is_active'
    )

    list_filter = (
        'role',
        'is_staff',
        'is_active'
    )

    fieldsets = UserAdmin.fieldsets + (
        ('MyTurn Details', {
            'fields': ('phone_number', 'role')
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ('MyTurn Details', {
            'classes': ('wide',),
            'fields': (
                'first_name',
                'last_name',
                'email',
                'phone_number',
                'role'
            )
        }),
    )


# Service Centre Administration
@admin.register(ServiceCentre)
class ServiceCentreAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'location',
        'phone_number',
        'is_active',
        'created_at'
    )

    list_filter = ('is_active',)

    search_fields = (
        'name',
        'location',
        'phone_number'
    )


# Provider Assignment Administration
@admin.register(ProviderAssignment)
class ProviderAssignmentAdmin(admin.ModelAdmin):

    list_display = (
        'provider',
        'service_centre',
        'assigned_at',
        'is_active'
    )

    list_filter = (
        'service_centre',
        'is_active'
    )

    search_fields = (
        'provider__username',
        'service_centre__name'
    )


# Ticket Administration
@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):

    list_display = (
        'ticket_number',
        'customer',
        'service_centre',
        'assigned_provider',
        'service_requested',
        'queue_position',
        'status',
        'created_at'
    )

    list_filter = (
        'status',
        'service_centre',
        'created_at'
    )

    search_fields = (
        'ticket_number',
        'customer__username',
        'customer__email',
        'service_requested',
        'assigned_provider__username'
    )

    ordering = ('-created_at',)