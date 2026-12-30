from django.core.mail import send_mail
from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.contrib.auth import views as auth_views

from .forms import (CustomerProfileForm, CustomerSignUpForm,   ServiceProviderCreationForm,
                    ProviderAssignmentForm,)
from .models import (
    Booking, Notification, ProviderAssignment, Service, ServiceCentre,
    ServiceCentreService, Ticket, TicketStatusEvent,
)

User = get_user_model()
ACTIVE_STATUSES = (Ticket.WAITING, Ticket.CALLED, Ticket.IN_SERVICE)


def create_user_notification(user, title, message):
    """
    Create an in-app notification and send the same
    notification to the user's registered email address.
    """

    notification = Notification.objects.create(
        user=user,
        title=title,
        message=message,
    )

    if user.email:
        def send_notification_email():
            send_mail(
                subject=f"MyTurn - {title}",
                message=(
                    f"Hello {user.first_name or user.username},\n\n"
                    f"{message}\n\n"
                    "Thank you for using MyTurn.\n"
                    "MyTurn Team"
                ),
                from_email=None,
                recipient_list=[user.email],
                fail_silently=True,
            )

        transaction.on_commit(send_notification_email)

    return notification

def send_myturn_email(user, subject, message):
    if not user.email:
        return

    def send_email():
        send_mail(
            subject=f"MyTurn - {subject}",
            message=(
                f"Hello {user.first_name or user.username},\n\n"
                f"{message}\n\n"
                "Thank you for using MyTurn.\n"
                "MyTurn Team"
            ),
            from_email=None,
            recipient_list=[user.email],
            fail_silently=True,
        )

    transaction.on_commit(send_email)

class PasswordResetConfirmEmailView(auth_views.PasswordResetConfirmView):

    def form_valid(self, form):
        response = super().form_valid(form)

        send_myturn_email(
            self.user,
            "Your password has been changed",
            "Your MyTurn account password was successfully reset. "
            "If you did not make this change, please contact MyTurn support."
        )

        return response    

def home(request):
    return render(request, "Digital_tickets/index.html")


def centre_payload(centres):
    return [{
        "id": centre.pk,
        "name": centre.name,
        "area": centre.location,
        "waitingTime": centre.people_waiting * centre.minutes_per_customer,
        "peopleWaiting": centre.people_waiting,
        "status": "available",
        "services": [{
            "id": row.service_id,
            "name": row.service.name,
            "estimatedMinutes": row.service.estimated_minutes,
        } for row in centre.centre_services.all() if row.is_active and row.service.is_active],
    } for centre in centres]


def ticket_payload(ticket):
    if ticket is None:
        return None
    ahead = queue_position(ticket) - \
        1 if ticket.status == Ticket.WAITING else 0
    return {
        "id": ticket.pk,
        "ticketNumber": ticket.ticket_number,
        "service": ticket.service_requested,
        "centre": ticket.service_centre.name,
        "area": ticket.service_centre.location,
        "peopleWaiting": ahead,
        "waitingTime": ahead * (ticket.service.estimated_minutes if ticket.service_id else ticket.service_centre.minutes_per_customer),
        "date": timezone.localtime(ticket.created_at).strftime("%b %d, %Y"),
        "status": ticket.get_status_display(),
    }


def service_centres(request):
    centres = ServiceCentre.objects.filter(is_active=True).annotate(
        people_waiting=Count("tickets", filter=Q(
            tickets__status=Ticket.WAITING))
    ).prefetch_related("centre_services__service")
    centre_data = centre_payload(centres)
    average_wait = round(sum(
        item["waitingTime"] for item in centre_data) / len(centre_data)) if centre_data else None
    return render(request, "Digital_tickets/service-centres.html", {
        "centres": centres, "centre_data": centre_data,
        "average_wait": average_wait,
    })


def services(request):
    query = request.GET.get("q", "").strip()
    centre_id = request.GET.get("centre", "")
    items = Service.objects.filter(
        is_active=True,
        centre_services__is_active=True,
        centre_services__service_centre__is_active=True,
    ).select_related().prefetch_related("centre_services__service_centre").distinct()
    if query:
        items = items.filter(Q(name__icontains=query) |
                             Q(description__icontains=query))
    if centre_id.isdigit():
        items = items.filter(
            centre_services__service_centre_id=centre_id,
            centre_services__service_centre__is_active=True,
            centre_services__is_active=True,
        )
    return render(request, "Digital_tickets/services.html", {
        "services": items, "query": query, "centre_id": centre_id,
        "centres": ServiceCentre.objects.filter(is_active=True).order_by("name"),
    })


def service_detail(request, service_id):
    service = get_object_or_404(
        Service.objects.filter(is_active=True).prefetch_related(
            "centre_services__service_centre"),
        pk=service_id,
    )
    centres = ServiceCentre.objects.filter(
        centre_services__service=service,
        centre_services__is_active=True,
        is_active=True,
    ).distinct()
    return render(request, "Digital_tickets/service-detail.html", {
        "service": service, "centres": centres,
    })


def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    form_data = None

    if request.method == "POST":
        form_data = request.POST.copy()
        form_data["phone_number"] = request.POST.get(
            "phone", request.POST.get("phone_number", "")
        )
        form_data["password1"] = request.POST.get(
            "password", request.POST.get("password1", "")
        )
        form_data["password2"] = request.POST.get(
            "confirm_password", request.POST.get("password2", "")
        )

    form = CustomerSignUpForm(form_data)

    if request.method == "POST" and form.is_valid():
        user = form.save()

        send_myturn_email(
            user,
            "Welcome to MyTurn!",
            "Your account has been created successfully. "
            "You can now book services and manage your queue through MyTurn. "
            "Thank you for choosing MyTurn!"
        )

        login(request, user)
        return redirect("dashboard")

    if request.method == "POST" and not form.is_valid():
        for field_errors in form.errors.values():
            for error in field_errors:
                messages.error(request, error)

    return render(
        request,
        "Digital_tickets/signup.html",
        {"form": form}
    )


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    if request.method == "POST":
        identifier = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        role = request.POST.get("account_type", "customer")
        candidate = User.objects.filter(username__iexact=identifier).first()
        if candidate is None:
            candidate = User.objects.filter(email__iexact=identifier).first()
        if candidate is None:
            candidate = User.objects.filter(phone_number=identifier).first()
        user = authenticate(request, username=candidate.username,
                            password=password) if candidate else None
        valid_role = bool(user and (
            (role == "administrator" and (user.is_staff or user.is_superuser)) or
            (role == "service_provider" and user.role == User.SERVICE_PROVIDER and not user.is_staff) or
            (role == "customer" and user.role ==
             User.CUSTOMER and not user.is_staff)
        ))
        if valid_role:
            login(request, user)
            return redirect("dashboard")
        messages.error(
            request, "The sign-in details or account type are incorrect.")
    return render(request, "Digital_tickets/login.html")


@login_required(login_url="login")
def logout_view(request):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    logout(request)
    return redirect("home")


@login_required(login_url="login")
def dashboard(request):
    if request.user.is_staff or request.user.is_superuser:
        return redirect("admin_dashboard")
    if request.user.role == User.SERVICE_PROVIDER:
        return redirect("provider_dashboard")
    ticket = Ticket.objects.filter(customer=request.user, status__in=ACTIVE_STATUSES).select_related(
        "service_centre").order_by("created_at").first()
    ahead = queue_position(
        ticket) - 1 if ticket and ticket.status == Ticket.WAITING else 0
    return render(request, "Digital_tickets/dashboard.html", {
        "ticket": ticket, "people_ahead": ahead,
        "estimated_wait": estimated_wait(ticket, ahead) if ticket else 0,
    })


@login_required(login_url="login")
@user_passes_test(lambda user: user.is_active and user.role in (User.CUSTOMER, User.SERVICE_PROVIDER) and not user.is_staff, login_url="dashboard")
def profile(request):
    form = CustomerProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your profile was updated.")
        return redirect("profile")
    return render(request, "Digital_tickets/profile.html", {"form": form})


def customer_required(view):
    return login_required(login_url="login")(
        user_passes_test(lambda user: user.is_active and not user.is_staff and user.role ==
                         User.CUSTOMER, login_url="dashboard")(view)
    )


def queue_position(ticket):
    if ticket.status != Ticket.WAITING:
        return 0
    earlier = Q(created_at__lt=ticket.created_at) | Q(
        created_at=ticket.created_at, pk__lt=ticket.pk,
    )
    return Ticket.objects.filter(
        service_centre=ticket.service_centre,
        status__in=ACTIVE_STATUSES,
    ).filter(earlier).count() + 1


def estimated_wait(ticket, people_ahead):
    minutes = ticket.service.estimated_minutes if ticket.service_id else ticket.service_centre.minutes_per_customer
    return people_ahead * minutes


def change_ticket_status(ticket, new_status, actor, note=""):
    previous = ticket.status
    ticket.status = new_status
    ticket.save(update_fields=["status", "updated_at"])
    TicketStatusEvent.objects.create(
        ticket=ticket, actor=actor, previous_status=previous,
        status=new_status, note=note,
    )
    if ticket.booking and new_status == Ticket.COMPLETED:
        ticket.booking.status = Booking.COMPLETED
        ticket.booking.save(update_fields=["status", "updated_at"])
    elif ticket.booking and new_status in (Ticket.CANCELLED, Ticket.SKIPPED):
        ticket.booking.status = Booking.CANCELLED
        ticket.booking.save(update_fields=["status", "updated_at"])


@customer_required
def get_ticket(request):
    centres = ServiceCentre.objects.filter(is_active=True).annotate(
        people_waiting=Count("tickets", filter=Q(
            tickets__status=Ticket.WAITING))
    ).prefetch_related("centre_services__service")
    if request.method == "POST":
        centre = get_object_or_404(ServiceCentre, pk=request.POST.get(
            "service_centre"), is_active=True)
        service_mapping = ServiceCentreService.objects.filter(
            service_centre=centre, service_id=request.POST.get(
                "service_requested"),
            service__is_active=True, is_active=True,
        ).select_related("service").first()
        active = Ticket.objects.filter(
            customer=request.user, status__in=ACTIVE_STATUSES).exists()
        if service_mapping is None:
            messages.error(request, "Choose a service from the list.")
        elif active:
            messages.error(
                request, "You already have an active ticket. Complete or cancel it before joining another queue.")
            return redirect("digital_ticket")
        else:
            try:
                with transaction.atomic():
                    ServiceCentre.objects.select_for_update().get(pk=centre.pk)
                    position = Ticket.objects.select_for_update().filter(
                        service_centre=centre, status__in=ACTIVE_STATUSES).count() + 1
                    booking = Booking.objects.create(
                        customer=request.user, service=service_mapping.service,
                        service_centre=centre,
                    )
                    ticket = Ticket.objects.create(customer=request.user, service_centre=centre,
                                                   service=service_mapping.service, booking=booking,
                                                   service_requested=service_mapping.service.name, queue_position=position)
                    TicketStatusEvent.objects.create(
                        ticket=ticket, actor=request.user, status=Ticket.WAITING,
                        note="Booking confirmed and ticket created.",
                    )
                    create_user_notification(
                         request.user,
                         "Booking confirmed",
                         f"Your {service_mapping.service.name} booking is confirmed."
                    )

                    create_user_notification(
                          request.user,
                         "Ticket created",
                         f"Ticket {ticket.ticket_number} joined the {centre.name} queue."
      )
    

            except IntegrityError:
                messages.error(request, "You already have an active ticket.")
                return redirect("digital_ticket")
            messages.success(
                request, f"Ticket {ticket.ticket_number} created.")
            return redirect("digital_ticket")
    return render(request, "Digital_tickets/get-ticket.html", {
        "centres": centres,
        "centre_data": centre_payload(centres),
    })


@customer_required
def digital_ticket(request):
    ticket = Ticket.objects.filter(customer=request.user, status__in=ACTIVE_STATUSES).select_related(
        "service_centre").order_by("created_at").first()
    ahead = queue_position(
        ticket) - 1 if ticket and ticket.status == Ticket.WAITING else 0
    return render(request, "Digital_tickets/digital-ticket.html", {
        "ticket": ticket, "people_ahead": ahead,
        "estimated_wait": estimated_wait(ticket, ahead) if ticket else 0,
        "ticket_data": ticket_payload(ticket),
    })


@customer_required
def track_queue(request):
    ticket = Ticket.objects.filter(customer=request.user, status__in=ACTIVE_STATUSES).select_related(
        "service_centre").order_by("created_at").first()
    ahead = queue_position(
        ticket) - 1 if ticket and ticket.status == Ticket.WAITING else 0
    return render(request, "Digital_tickets/track-queue.html", {
        "ticket": ticket, "people_ahead": ahead,
        "estimated_wait": estimated_wait(ticket, ahead) if ticket else 0,
        "ticket_data": ticket_payload(ticket),
    })


@customer_required
def cancel_ticket(request, ticket_id):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    with transaction.atomic():
        ticket = get_object_or_404(Ticket.objects.select_for_update(
        ), pk=ticket_id, customer=request.user, status=Ticket.WAITING)
        change_ticket_status(ticket, Ticket.CANCELLED,
                             request.user, "Cancelled by customer.")
        create_user_notification(
    request.user,
    "Ticket cancelled",
    f"Ticket {ticket.ticket_number} was cancelled."
)
    messages.success(request, "Your ticket has been cancelled.")
    return redirect("ticket_history")


@customer_required
def ticket_history(request):
    if request.method == "POST" and request.POST.get("action") == "clear_history":
        with transaction.atomic():
            bookings = list(Booking.objects.filter(
                customer=request.user).values_list("pk", flat=True))
            Ticket.objects.filter(customer=request.user).delete()
            Booking.objects.filter(customer=request.user,
                                   pk__in=bookings).delete()
        return redirect("ticket_history")
    tickets = Ticket.objects.filter(customer=request.user).select_related(
        "service_centre").order_by("-created_at")
    history_data = [{
        "ticketNumber": ticket.ticket_number,
        "service": ticket.service_requested,
        "centre": ticket.service_centre.name,
        "status": ticket.status,
        "date": timezone.localtime(ticket.created_at).strftime("%b %d, %Y"),
    } for ticket in tickets]
    return render(request, "Digital_tickets/ticket-history.html", {
        "tickets": tickets, "history_data": history_data,
    })


@customer_required
def notifications(request):
    items = Notification.objects.filter(user=request.user)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "mark_read":
            items.filter(is_read=False).update(is_read=True)
        elif action == "mark_one":
            items.filter(pk=request.POST.get(
                "notification_id")).update(is_read=True)
        elif action == "clear":
            items.delete()
        return redirect("notifications")
    notification_data = [{
        "id": item.pk, "title": item.title, "message": item.message,
        "date": timezone.localtime(item.created_at).strftime("%b %d, %Y, %I:%M %p"),
        "read": item.is_read,
    } for item in items]
    return render(request, "Digital_tickets/notifications.html", {
        "notifications": items, "notification_data": notification_data,
    })


@login_required(login_url="login")
@user_passes_test(lambda user: user.is_active and user.role == User.SERVICE_PROVIDER and not user.is_staff, login_url="dashboard")
def provider_dashboard(request):
    assignments = list(ProviderAssignment.objects.filter(
        provider=request.user, is_active=True, service_centre__is_active=True,
    ).select_related("service_centre").prefetch_related("services"))
    centres = [assignment.service_centre for assignment in assignments]
    assignment_by_centre = {
        assignment.service_centre_id: assignment for assignment in assignments}

    def permitted_service_ids(assignment):
        selected = list(assignment.services.values_list("pk", flat=True))
        if selected:
            return selected
        return list(ServiceCentreService.objects.filter(
            service_centre=assignment.service_centre, is_active=True,
            service__is_active=True,
        ).values_list("service_id", flat=True))

    if request.method == "POST":
        centre = get_object_or_404(
            centres, pk=request.POST.get("service_centre"))
        assignment = assignment_by_centre[centre.pk]
        service_ids = permitted_service_ids(assignment)
        explicit_service_scope = assignment.services.exists()
        action = request.POST.get("action")
        try:
            with transaction.atomic():
                ServiceCentre.objects.select_for_update().get(pk=centre.pk)
                if action == "call_next":
                    if Ticket.objects.select_for_update().filter(
                        assigned_provider=request.user,
                        status__in=(Ticket.CALLED, Ticket.IN_SERVICE),
                    ).exists():
                        messages.error(
                            request, "Complete or skip your current ticket before calling another customer.")
                    else:
                        eligible = Ticket.objects.select_for_update().filter(
                            service_centre=centre, status=Ticket.WAITING,
                        )
                        if explicit_service_scope:
                            eligible = eligible.filter(
                                service_id__in=service_ids)
                        elif service_ids:
                            eligible = eligible.filter(
                                Q(service_id__in=service_ids) | Q(service__isnull=True))
                        else:
                            eligible = eligible.none()
                        next_ticket = eligible.order_by(
                            "created_at", "pk").first()
                        if next_ticket:
                            change_ticket_status(
                                next_ticket, Ticket.CALLED, request.user, "Called by provider.")
                            next_ticket.assigned_provider = request.user
                            next_ticket.save(
                                update_fields=["assigned_provider", "updated_at"])
                            create_user_notification(
                                  next_ticket.customer,
                                 "Your ticket was called",
                                 f"Ticket {next_ticket.ticket_number} has been called at {centre.name}."
                            )
                            
                            messages.success(
                                request, f"Called {next_ticket.ticket_number}.")
                        else:
                            messages.info(
                                request, "There are no eligible waiting tickets at this centre.")
                else:
                    ticket = get_object_or_404(
                        Ticket.objects.select_for_update(), pk=request.POST.get("ticket"),
                        service_centre=centre,
                    )
                    if explicit_service_scope and ticket.service_id not in service_ids:
                        return HttpResponseNotAllowed(["POST"])
                    if not explicit_service_scope and ticket.service_id and ticket.service_id not in service_ids:
                        return HttpResponseNotAllowed(["POST"])
                    if action == "start" and ticket.status == Ticket.CALLED and ticket.assigned_provider_id == request.user.pk:
                        change_ticket_status(
                            ticket, Ticket.IN_SERVICE, request.user, "Service started.")
                    elif action == "complete" and ticket.status == Ticket.IN_SERVICE and ticket.assigned_provider_id == request.user.pk:
                        change_ticket_status(
                            ticket, Ticket.COMPLETED, request.user, "Service completed.")
                    elif action == "skip" and ticket.status in (Ticket.WAITING, Ticket.CALLED) and (ticket.status == Ticket.WAITING or ticket.assigned_provider_id == request.user.pk):
                        change_ticket_status(
                            ticket, Ticket.SKIPPED, request.user, "Skipped or marked as missed by provider.")
                    else:
                        messages.error(
                            request, "That ticket can no longer be updated.")
                        return redirect("provider_dashboard")
                    if action in ("start", "complete", "skip"):
                        title = "Ticket skipped" if action == "skip" else "Ticket update"
                        create_user_notification(
                              ticket.customer,
                              title,
                             f"Ticket {ticket.ticket_number} is now {ticket.get_status_display().lower()}."
)
                        messages.success(
                            request, f"Ticket {ticket.ticket_number} updated.")
        except IntegrityError:
            messages.error(
                request, "Another provider action updated this queue. Refresh and try again.")
        return redirect("provider_dashboard")

    queues = []
    for assignment in assignments:
        service_ids = permitted_service_ids(assignment)
        explicit_service_scope = assignment.services.exists()
        eligible = Ticket.objects.filter(
            service_centre=assignment.service_centre,
            status__in=ACTIVE_STATUSES,
        ).select_related("customer", "service")
        if explicit_service_scope:
            eligible = eligible.filter(service_id__in=service_ids)
        elif service_ids:
            eligible = eligible.filter(
                Q(service_id__in=service_ids) | Q(service__isnull=True))
        else:
            eligible = eligible.none()
        queues.append((assignment.service_centre,
                      eligible.order_by("created_at", "pk")))

    provider_scope = Q(pk__in=[])
    for assignment in assignments:
        ids = permitted_service_ids(assignment)
        if assignment.services.exists():
            provider_scope |= Q(
                service_centre=assignment.service_centre, service_id__in=ids)
        else:
            provider_scope |= Q(service_centre=assignment.service_centre)
    provider_tickets = Ticket.objects.filter(provider_scope)
    stats = {
        "today": provider_tickets.filter(created_at__date=timezone.localdate()).count(),
        "waiting": provider_tickets.filter(status=Ticket.WAITING).count(),
        "completed": provider_tickets.filter(status=Ticket.COMPLETED, updated_at__date=timezone.localdate()).count(),
    }
    recent_events = TicketStatusEvent.objects.filter(
        ticket__service_centre__in=centres,
    ).select_related("ticket", "actor").order_by("-created_at")[:20]
    return render(request, "Digital_tickets/service-provider-dashboard.html", {
        "queues": queues, "stats": stats, "recent_events": recent_events,
    })


@login_required(login_url="login")
@user_passes_test(lambda user: user.is_active and (user.is_staff or user.is_superuser), login_url="dashboard")
def admin_dashboard(request):
    stats = {
        "users": User.objects.filter(is_active=True).count(),
        "centres": ServiceCentre.objects.filter(is_active=True).count(),
        "tickets": Ticket.objects.count(),
        "waiting": Ticket.objects.filter(status=Ticket.WAITING).count(),
        "completed": Ticket.objects.filter(status=Ticket.COMPLETED, updated_at__date=timezone.localdate()).count(),
    }
    return render(request, "Digital_tickets/admin-dashboard.html", {"stats": stats})


@login_required
@user_passes_test(lambda user: user.is_staff or user.is_superuser)
def provider_management(request):

    provider_form = ServiceProviderCreationForm()
    assignment_form = ProviderAssignmentForm()

    if request.method == "POST":

        # Create a provider account
        if "create_provider" in request.POST:

            provider_form = ServiceProviderCreationForm(request.POST)

            if provider_form.is_valid():
                provider = provider_form.save()
                send_myturn_email(
         provider,
        "Your service provider account is ready",
        "An administrator has created your MyTurn service provider account. "
        "You can now sign in using your registered email or username. "
        "If you need to set or change your password, use the Forgot Password option."
    )

                messages.success(
                    request,
                    f"Provider account for {provider.username} created successfully."
                )

                return redirect("provider_management")

        # Assign a provider to a service centre
        elif "assign_provider" in request.POST:

            assignment_form = ProviderAssignmentForm(request.POST)

            if assignment_form.is_valid():
                assignment_form.save()

                messages.success(
                    request,
                    "Service provider assigned successfully."
                )

                return redirect("provider_management")

    providers = User.objects.filter(
        role=User.SERVICE_PROVIDER
    ).prefetch_related("centre_assignments__service_centre")

    assignments = ProviderAssignment.objects.select_related(
        "provider",
        "service_centre",
    ).prefetch_related("services").order_by("-assigned_at")

    context = {
        "provider_form": provider_form,
        "assignment_form": assignment_form,
        "providers": providers,
        "assignments": assignments,
    }

    return render(
        request,
        "Digital_tickets/provider-management.html",
        context
    )


@login_required(login_url="login")
@user_passes_test(lambda user: user.is_active and (user.is_staff or user.is_superuser), login_url="dashboard")
def admin_reports(request):
    centre_reports = ServiceCentre.objects.annotate(
        total_tickets=Count("tickets"),
        waiting_tickets=Count("tickets", filter=Q(
            tickets__status=Ticket.WAITING)),
        completed_tickets=Count("tickets", filter=Q(
            tickets__status=Ticket.COMPLETED)),
    ).order_by("name")
    activity = TicketStatusEvent.objects.select_related(
        "ticket", "actor").order_by("-created_at")[:100]
    return render(request, "Digital_tickets/admin-reports.html", {
        "centre_reports": centre_reports, "activity": activity,
    })
