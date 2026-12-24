
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.decorators import login_required
from django.db.models import Q


User = get_user_model()


def home(request):
    return render(request, 'Digital_tickets/index.html')


def service_centres(request):
    return render(request, 'Digital_tickets/service-centres.html')


def signup(request):

    if request.method == "POST":

        full_name = request.POST.get("full_name", "").strip()
        username = request.POST.get("username", "").strip()
        phone = request.POST.get("phone", "").strip()
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if not all([full_name, username, phone, email, password]):
            messages.error(request, "Please fill in all required fields.")
            return render(request, 'Digital_tickets/signup.html')

        if User.objects.filter(username__iexact=username).exists():
            messages.error(request, "Username already exists.")
            return render(request, 'Digital_tickets/signup.html')

        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, "Email already registered.")
            return render(request, 'Digital_tickets/signup.html')

        if User.objects.filter(phone_number=phone).exists():
            messages.error(request, "Phone number already registered.")
            return render(request, 'Digital_tickets/signup.html')

        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return render(request, 'Digital_tickets/signup.html')

        name_parts = full_name.split(maxsplit=1)
        first_name = name_parts[0]
        last_name = name_parts[1] if len(name_parts) > 1 else ""

        new_user = User(
            username=username,
            email=email,
            phone_number=phone,
            first_name=first_name,
            last_name=last_name
        )

        try:
            validate_password(password, user=new_user)

        except ValidationError as error:
            for error_message in error.messages:
                messages.error(request, error_message)

            return render(request, 'Digital_tickets/signup.html')

        new_user.set_password(password)
        new_user.save()

        auth_login(request, new_user)

        return redirect('dashboard')

    return render(request, 'Digital_tickets/signup.html')


@login_required(login_url='login')
def dashboard(request):

    if request.user.is_staff or request.user.is_superuser:
        return redirect('admin_dashboard')

    if request.user.role == 'service_provider':
        return redirect('provider_dashboard')

    return render(
        request,
        'Digital_tickets/dashboard.html'
    )


def get_ticket(request):
    return render(request, 'Digital_tickets/get-ticket.html')


def digital_ticket(request):
    return render(request, 'Digital_tickets/digital-ticket.html')


def track_queue(request):
    return render(request, 'Digital_tickets/track-queue.html')


def ticket_history(request):
    return render(request, 'Digital_tickets/ticket-history.html')


def notifications(request):
    return render(request, 'Digital_tickets/notifications.html')


# Customer Login
def login_view(request):

    if request.method == "POST":

        login_identifier = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        account_type = request.POST.get("account_type", "customer")

        user_record = User.objects.filter(
            Q(username__iexact=login_identifier) |
            Q(email__iexact=login_identifier) |
            Q(phone_number=login_identifier)
        ).first()

        user = None

        if user_record:
            user = authenticate(
                request,
                username=user_record.username,
                password=password
            )

        if user is None:

            messages.error(
                request,
                "Invalid username, phone number, email or password."
            )

        elif account_type == "administrator":

            if user.is_staff or user.is_superuser:
                auth_login(request, user)
                return redirect('admin_dashboard')

            messages.error(
                request,
                "This account is not an administrator account."
            )

        elif account_type == "service_provider":

            if user.role == 'service_provider' and not (
                user.is_staff or user.is_superuser
            ):
                auth_login(request, user)
                return redirect('provider_dashboard')

            messages.error(
                request,
                "This account is not a service provider account."
            )

        elif account_type == "customer":

            if user.role == 'customer' and not (
                user.is_staff or user.is_superuser
            ):
                auth_login(request, user)
                return redirect('dashboard')

            messages.error(
                request,
                "This account is not a customer account."
            )

        else:

            messages.error(
                request,
                "Invalid account type selected."
            )

    return render(request, 'Digital_tickets/login.html')



       
def logout_view(request):
    auth_logout(request)
    return redirect('login')

@login_required(login_url='login')
def provider_dashboard(request):

    if request.user.is_staff or request.user.is_superuser:
        return redirect('admin_dashboard')

    if request.user.role != 'service_provider':
        messages.error(request, "You are not authorised to access this page.")
        return redirect('dashboard')

    return render(
        request,
        'Digital_tickets/service-provider-dashboard.html'
    )


@login_required(login_url='login')
def admin_dashboard(request):

    if not request.user.is_staff and not request.user.is_superuser:
        messages.error(request, "You are not authorised to access this page.")
        return redirect('dashboard')

    return render(
        request,
        'Digital_tickets/admin-dashboard.html'
    )
