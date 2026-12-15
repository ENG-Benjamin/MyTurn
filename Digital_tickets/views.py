from django.shortcuts import render


def home(request):
    return render(request, 'Digital_tickets/index.html')


def service_centres(request):
    return render(request, 'Digital_tickets/service-centres.html')