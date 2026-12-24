from django.db import models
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

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name    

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
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'

    STATUS_CHOICES = [
        (WAITING, 'Waiting'),
        (CALLED, 'Called'),
        (IN_SERVICE, 'In Service'),
        (COMPLETED, 'Completed'),
        (CANCELLED, 'Cancelled'),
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

    def save(self, *args, **kwargs):

        if not self.ticket_number:
            self.ticket_number = (
                f"MT-{uuid.uuid4().hex[:8].upper()}"
            )

        super().save(*args, **kwargs)

    def __str__(self):
        return self.ticket_number      