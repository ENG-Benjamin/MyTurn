from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    CustomUser,
    ServiceCentre,
    ProviderAssignment,
    Ticket,
    Notification,
    Service,
    ServiceCentreService,
    Booking,
    TicketStatusEvent,
)

from .forms import CustomUserCreationForm, CustomUserChangeForm, ServiceAdminForm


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

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'username',
                'password1',
                'password2',
            ),
        }),
        ('MyTurn Details', {
            'classes': ('wide',),
            'fields': (
                'first_name',
                'last_name',
                'email',
                'phone_number',
                'role',
            ),
        }),
    )


class ServiceCentreServiceInline(admin.TabularInline):
    model = ServiceCentreService
    extra = 1


# Service Centre Administration
@admin.register(ServiceCentre)
class ServiceCentreAdmin(admin.ModelAdmin):
    inlines = (ServiceCentreServiceInline,)

    list_display = (
        'name',
        'location',
        'phone_number',
        'minutes_per_customer',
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
    filter_horizontal = ("services",)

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


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    form = ServiceAdminForm
    list_display = ("name", "estimated_minutes", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "description")


@admin.register(ServiceCentreService)
class ServiceCentreServiceAdmin(admin.ModelAdmin):
    list_display = ("service", "service_centre", "is_active")
    list_filter = ("is_active", "service_centre")
    search_fields = ("service__name", "service_centre__name")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "service",
                    "service_centre", "status", "created_at")
    list_filter = ("status", "service_centre", "created_at")
    search_fields = ("customer__username", "service__name",
                     "service_centre__name")
    readonly_fields = ("customer", "service",
                       "service_centre", "created_at", "updated_at")


@admin.register(TicketStatusEvent)
class TicketStatusEventAdmin(admin.ModelAdmin):
    list_display = ("ticket", "previous_status",
                    "status", "actor", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("ticket__ticket_number", "actor__username", "note")
    readonly_fields = ("ticket", "actor", "previous_status",
                       "status", "note", "created_at")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'is_read', 'created_at')
    list_filter = ('is_read', 'created_at')
    search_fields = ('title', 'message', 'user__username', 'user__email')
