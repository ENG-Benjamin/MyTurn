
from django.shortcuts import render


def home(request):
    return render(request, 'Digital_tickets/index.html')


def service_centres(request):
    return render(request, 'Digital_tickets/service-centres.html')


def login(request):
    return render(request, 'Digital_tickets/login.html')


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
