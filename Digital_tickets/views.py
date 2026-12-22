
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib import messages
from django.contrib.auth import get_user_model


User = get_user_model()


def home(request):
    return render(request, 'Digital_tickets/index.html')


def service_centres(request):
    return render(request, 'Digital_tickets/service-centres.html')


def signup(request):
    return render(request, 'Digital_tickets/signup.html')


def dashboard(request):
    return render(request, 'Digital_tickets/dashboard.html')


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

        phone_or_email = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        username = None

        # Check whether the customer entered an email
        if "@" in phone_or_email:

            try:
                user_record = User.objects.get(email__iexact=phone_or_email)
                username = user_record.get_username()

            except User.DoesNotExist:
                username = None

        else:

            # Search using the customer's phone number
            try:
                user_record = User.objects.get(phone_number=phone_or_email)
                username = user_record.get_username()

            except User.DoesNotExist:
                username = None

        # Authenticate the customer
        user = None

        if username:
            user = authenticate(request, username=username, password=password)

        # Check login result
        if user is not None:
            auth_login(request, user)
            return redirect("dashboard")

        else:
            messages.error(request, "Invalid phone number/email or password.")

    return render(request, 'Digital_tickets/login.html')

def logout_view(request):
    auth_logout(request)
    return redirect('login')
