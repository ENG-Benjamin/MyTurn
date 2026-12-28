from django.db import models
from django.db.models import Q
from django.contrib.auth.models import AbstractUser
import uuid


class CustomUser(AbstractUser):

    CUSTOMER = 'customer'
    SERVICE_PROVIDER = 'service_provider'

    ROLE_CHOICES = [
        (CUSTOMER, 'Customer'),
        (SERVICE_PROVIDER, 'Service Provider'),
    ]

    phone_number = models.CharField(
        max_length=20,
        unique=True
    )

    email = models.EmailField(
        unique=True
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default=CUSTOMER
    )

    def __str__(self):
        return self.username

class ServiceCentre(models.Model):

    name = models.CharField(max_length=150)

    location = models.CharField(max_length=255)

    phone_number = models.CharField(
        max_length=20,
        blank=True
    )

    is_active = models.BooleanField(default=True)

    minutes_per_customer = models.PositiveSmallIntegerField(default=5)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Service(models.Model):
    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True)
    estimated_minutes = models.PositiveSmallIntegerField(default=15)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return self.name


class ServiceCentreService(models.Model):
    service_centre = models.ForeignKey(
        ServiceCentre, on_delete=models.CASCADE, related_name="centre_services"
    )
    service = models.ForeignKey(
        Service, on_delete=models.PROTECT, related_name="centre_services"
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("service_centre", "service"),
                name="unique_service_at_centre",
            )
        ]
        ordering = ("service__name",)

    def __str__(self):
        return f"{self.service.name} — {self.service_centre.name}"

class ProviderAssignment(models.Model):

    provider = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='centre_assignments',
        limit_choices_to={'role': 'service_provider'}
    )

    service_centre = models.ForeignKey(
        ServiceCentre,
        on_delete=models.CASCADE,
        related_name='provider_assignments'
    )

    services = models.ManyToManyField(
        Service, related_name="provider_assignments", blank=True
    )

    assigned_at = models.DateTimeField(auto_now_add=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['provider', 'service_centre'],
                name='unique_provider_centre'
            )
        ]

    def __str__(self):
        return f"{self.provider.username} - {self.service_centre.name}" 
class Ticket(models.Model):

    WAITING = 'waiting'
    CALLED = 'called'
    IN_SERVICE = 'in_service'
    SKIPPED = 'skipped'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'

    STATUS_CHOICES = [
        (WAITING, 'Waiting'),
        (CALLED, 'Called'),
        (IN_SERVICE, 'In Service'),
        (COMPLETED, 'Completed'),
        (CANCELLED, 'Cancelled'),
        (SKIPPED, 'Skipped'),
    ]

    ticket_number = models.CharField(
        max_length=20,
        unique=True,
        blank=True
    )

    customer = models.ForeignKey(
        CustomUser,
        on_delete=models.PROTECT,
        related_name='customer_tickets',
        limit_choices_to={'role': 'customer'}
    )

    service_centre = models.ForeignKey(
        ServiceCentre,
        on_delete=models.PROTECT,
        related_name='tickets'
    )

    assigned_provider = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_tickets',
        limit_choices_to={'role': 'service_provider'}
    )

    service_requested = models.CharField(max_length=150)

    service = models.ForeignKey(
        Service, on_delete=models.PROTECT, null=True, blank=True,
        related_name="tickets"
    )

    booking = models.OneToOneField(
        "Booking", on_delete=models.PROTECT, null=True, blank=True,
        related_name="ticket"
    )

    queue_position = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=WAITING
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("customer",),
                condition=Q(status__in=("waiting", "called", "in_service")),
                name="one_active_ticket_per_customer",
            ),
            models.UniqueConstraint(
                fields=("assigned_provider",),
                condition=Q(status__in=("called", "in_service"), assigned_provider__isnull=False),
                name="one_active_ticket_per_provider",
            ),
        ]

    def save(self, *args, **kwargs):

        if not self.ticket_number:
            self.ticket_number = (
                f"MT-{uuid.uuid4().hex[:16].upper()}"
            )

        super().save(*args, **kwargs)

    def __str__(self):
        return self.ticket_number


class Booking(models.Model):
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    STATUS_CHOICES = (
        (CONFIRMED, "Confirmed"),
        (CANCELLED, "Cancelled"),
        (COMPLETED, "Completed"),
    )

    customer = models.ForeignKey(
        CustomUser, on_delete=models.PROTECT, related_name="bookings"
    )
    service = models.ForeignKey(Service, on_delete=models.PROTECT, related_name="bookings")
    service_centre = models.ForeignKey(
        ServiceCentre, on_delete=models.PROTECT, related_name="bookings"
    )
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=CONFIRMED)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("customer",), condition=Q(status="confirmed"),
                name="one_confirmed_booking_per_customer",
            )
        ]

    def __str__(self):
        return f"{self.service.name} — {self.customer.username}"


class TicketStatusEvent(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="status_events")
    actor = models.ForeignKey(
        CustomUser, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="ticket_status_events"
    )
    previous_status = models.CharField(max_length=20, blank=True)
    status = models.CharField(max_length=20, choices=Ticket.STATUS_CHOICES)
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at",)

    def __str__(self):
        return f"{self.ticket.ticket_number}: {self.status}"


class Notification(models.Model):
    user = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="notifications"
    )
    title = models.CharField(max_length=120)
    message = models.TextField(max_length=500)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.title} — {self.user.username}"
