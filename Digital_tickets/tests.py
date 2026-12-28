from django.test import TestCase
from django.urls import reverse

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.core import mail
from django.urls import resolve

from .models import (
    Booking, CustomUser, Notification, ProviderAssignment, Service,
    ServiceCentre, ServiceCentreService, Ticket, TicketStatusEvent,
)


class CustomerTicketFlowTests(TestCase):
    def setUp(self):
        self.centre = ServiceCentre.objects.create(name="Central", location="Kigali")
        self.service = Service.objects.create(name="SIM Replacement", estimated_minutes=10)
        ServiceCentreService.objects.create(service_centre=self.centre, service=self.service)
        self.customer = CustomUser.objects.create_user(
            username="customer", password="Safe-test-pass-482!", email="customer@example.test",
            phone_number="0788000001",
        )
        self.other = CustomUser.objects.create_user(
            username="other", password="Safe-test-pass-482!", email="other@example.test",
            phone_number="0788000002",
        )

    def test_signup_creates_customer_and_logs_in(self):
        response = self.client.post(reverse("signup"), {
            "full_name": "New Customer", "username": "newcustomer", "email": "new@example.test",
            "phone_number": "0788000003", "password1": "Long-test-pass-493!",
            "password2": "Long-test-pass-493!",
        })
        self.assertRedirects(response, reverse("dashboard"))
        user = CustomUser.objects.get(username="newcustomer")
        self.assertEqual(user.role, CustomUser.CUSTOMER)
        self.assertEqual(user.first_name, "New")

    def test_customer_creates_shared_database_ticket_and_notification(self):
        self.client.force_login(self.customer)
        response = self.client.post(reverse("get_ticket"), {
            "service_centre": self.centre.pk, "service_requested": self.service.pk,
        })
        self.assertRedirects(response, reverse("digital_ticket"))
        ticket = Ticket.objects.get(customer=self.customer)
        booking = Booking.objects.get(customer=self.customer)
        self.assertEqual(ticket.booking, booking)
        self.assertEqual(ticket.service, self.service)
        self.assertEqual(ticket.queue_position, 1)
        self.assertTrue(Notification.objects.filter(user=self.customer, title="Ticket created").exists())
        self.assertTrue(TicketStatusEvent.objects.filter(ticket=ticket, status=Ticket.WAITING).exists())

    def test_customer_cannot_create_two_active_tickets(self):
        Ticket.objects.create(customer=self.customer, service_centre=self.centre, service_requested="Mobile Money")
        self.client.force_login(self.customer)
        response = self.client.post(reverse("get_ticket"), {
            "service_centre": self.centre.pk, "service_requested": self.service.pk,
        })
        self.assertRedirects(response, reverse("digital_ticket"))
        self.assertEqual(Ticket.objects.filter(customer=self.customer).count(), 1)

    def test_customer_cannot_view_or_cancel_another_customers_ticket(self):
        ticket = Ticket.objects.create(customer=self.customer, service_centre=self.centre, service_requested="Mobile Money")
        self.client.force_login(self.other)
        response = self.client.get(reverse("digital_ticket"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, ticket.ticket_number)
        self.assertEqual(self.client.post(reverse("cancel_ticket", args=[ticket.pk])).status_code, 404)

    def test_ticket_views_require_sign_in(self):
        for name in ("dashboard", "get_ticket", "digital_ticket", "track_queue", "ticket_history", "notifications"):
            with self.subTest(view=name):
                response = self.client.get(reverse(name))
                self.assertRedirects(response, f"{reverse('login')}?next={reverse(name)}")

    def test_customer_pages_render_with_the_existing_page_templates(self):
        self.client.force_login(self.customer)
        for name in (
            "dashboard", "service_centres", "get_ticket", "digital_ticket",
            "track_queue", "ticket_history", "notifications",
        ):
            with self.subTest(view=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_provider_can_call_and_complete_assigned_queue_ticket(self):
        provider = CustomUser.objects.create_user(
            username="provider", password="Safe-test-pass-482!", email="provider@example.test",
            phone_number="0788000004", role=CustomUser.SERVICE_PROVIDER,
        )
        assignment = ProviderAssignment.objects.create(provider=provider, service_centre=self.centre)
        assignment.services.add(self.service)
        booking = Booking.objects.create(
            customer=self.customer, service=self.service, service_centre=self.centre,
        )
        ticket = Ticket.objects.create(customer=self.customer, service_centre=self.centre,
            booking=booking, service=self.service, service_requested=self.service.name)
        self.client.force_login(provider)
        self.client.post(reverse("provider_dashboard"), {"service_centre": self.centre.pk, "action": "call_next"})
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Ticket.CALLED)
        self.assertEqual(ticket.assigned_provider, provider)
        self.client.post(reverse("provider_dashboard"), {
            "service_centre": self.centre.pk, "ticket": ticket.pk, "action": "start",
        })
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Ticket.IN_SERVICE)
        self.client.post(reverse("provider_dashboard"), {
            "service_centre": self.centre.pk, "ticket": ticket.pk, "action": "complete",
        })
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Ticket.COMPLETED)
        self.assertEqual(Notification.objects.filter(user=self.customer).count(), 3)
        self.assertEqual(Booking.objects.get(customer=self.customer).status, Booking.COMPLETED)

    def test_provider_cannot_call_another_service_or_call_twice(self):
        provider = CustomUser.objects.create_user(
            username="provider", password="Safe-test-pass-482!", email="provider@example.test",
            phone_number="0788000004", role=CustomUser.SERVICE_PROVIDER,
        )
        assignment = ProviderAssignment.objects.create(provider=provider, service_centre=self.centre)
        assignment.services.add(self.service)
        other_service = Service.objects.create(name="Other service")
        other = CustomUser.objects.create_user(
            username="othercustomer", password="Safe-test-pass-482!", email="othercustomer@example.test",
            phone_number="0788000005",
        )
        in_scope = Ticket.objects.create(customer=self.customer, service_centre=self.centre,
            service=self.service, service_requested=self.service.name)
        out_of_scope = Ticket.objects.create(customer=other, service_centre=self.centre,
            service=other_service, service_requested=other_service.name)
        self.client.force_login(provider)
        self.client.post(reverse("provider_dashboard"), {"service_centre": self.centre.pk, "action": "call_next"})
        in_scope.refresh_from_db()
        out_of_scope.refresh_from_db()
        self.assertEqual(in_scope.status, Ticket.CALLED)
        self.assertEqual(out_of_scope.status, Ticket.WAITING)
        self.client.post(reverse("provider_dashboard"), {"service_centre": self.centre.pk, "action": "call_next"})
        self.assertEqual(Ticket.objects.get(pk=out_of_scope.pk).status, Ticket.WAITING)

    def test_provider_can_skip_missed_ticket_and_customer_is_notified(self):
        provider = CustomUser.objects.create_user(
            username="provider", password="Safe-test-pass-482!", email="provider@example.test",
            phone_number="0788000004", role=CustomUser.SERVICE_PROVIDER,
        )
        assignment = ProviderAssignment.objects.create(provider=provider, service_centre=self.centre)
        assignment.services.add(self.service)
        ticket = Ticket.objects.create(customer=self.customer, service_centre=self.centre,
            service=self.service, service_requested=self.service.name)
        self.client.force_login(provider)
        self.client.post(reverse("provider_dashboard"), {
            "service_centre": self.centre.pk, "ticket": ticket.pk, "action": "skip",
        })
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Ticket.SKIPPED)
        self.assertTrue(Notification.objects.filter(user=self.customer, title="Ticket skipped").exists())

    def test_unassigned_provider_sees_assignment_guidance(self):
        provider = CustomUser.objects.create_user(
            username="provider", password="Safe-test-pass-482!", email="provider@example.test",
            phone_number="0788000004", role=CustomUser.SERVICE_PROVIDER,
        )
        self.client.force_login(provider)
        response = self.client.get(reverse("provider_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No centre is assigned")


class PublicCentreTests(TestCase):
    def test_only_active_centres_are_public(self):
        active = ServiceCentre.objects.create(name="Open centre", location="Kigali")
        ServiceCentre.objects.create(name="Closed centre", location="Kigali", is_active=False)
        response = self.client.get(reverse("service_centres"))
        self.assertContains(response, active.name)
        self.assertNotContains(response, "Closed centre")

    def test_static_assets_and_new_routes_resolve(self):
        self.assertTrue(finders.find("Digital_tickets/css/style.css"))
        self.assertTrue(finders.find("Digital_tickets/css/page.css"))
        self.assertTrue(finders.find("Digital_tickets/js/app.js"))
        for name in ("services", "profile", "admin_reports", "service_detail"):
            with self.subTest(route=name):
                args = [1] if name == "service_detail" else []
                self.assertIsNotNone(resolve(reverse(name, args=args)))

    def test_customer_login_logout_and_profile_update(self):
        customer = CustomUser.objects.create_user(
            username="profileuser", password="Safe-test-pass-482!",
            email="profile@example.test", phone_number="0788000010",
        )
        self.client.post(reverse("login"), {
            "username": customer.email, "password": "Safe-test-pass-482!",
            "account_type": "customer",
        })
        response = self.client.post(reverse("profile"), {
            "first_name": "Updated", "last_name": "Name",
            "email": customer.email, "phone_number": customer.phone_number,
        })
        self.assertRedirects(response, reverse("profile"))
        customer.refresh_from_db()
        self.assertEqual(customer.first_name, "Updated")
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("home"))

    def test_admin_dashboard_requires_staff_and_reports_render_for_staff(self):
        user = get_user_model().objects.create_superuser(
            username="root", password="Safe-test-pass-482!", email="root@example.test",
            phone_number="0788000009",
        )
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("admin_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin_reports")).status_code, 200)

    def test_booking_and_ticket_form_rejects_unavailable_service(self):
        user = CustomUser.objects.create_user(
            username="customer", password="Safe-test-pass-482!", email="customer@example.test",
            phone_number="0788000001",
        )
        centre = ServiceCentre.objects.create(name="Central", location="Kigali")
        self.client.force_login(user)
        response = self.client.post(reverse("get_ticket"), {
            "service_centre": centre.pk, "service_requested": "999999",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Ticket.objects.exists())
        self.assertFalse(Booking.objects.exists())

    def test_customer_can_cancel_waiting_booking_and_get_notification(self):
        customer = CustomUser.objects.create_user(
            username="canceluser", password="Safe-test-pass-482!",
            email="cancel@example.test", phone_number="0788000011",
        )
        service = Service.objects.create(name="Replacement")
        centre = ServiceCentre.objects.create(name="North centre", location="Kigali")
        booking = Booking.objects.create(customer=customer, service=service, service_centre=centre)
        ticket = Ticket.objects.create(
            customer=customer, service_centre=centre, service=service,
            booking=booking, service_requested=service.name,
        )
        self.client.force_login(customer)
        response = self.client.post(reverse("cancel_ticket", args=[ticket.pk]))
        self.assertRedirects(response, reverse("ticket_history"))
        ticket.refresh_from_db()
        booking.refresh_from_db()
        self.assertEqual(ticket.status, Ticket.CANCELLED)
        self.assertEqual(booking.status, Booking.CANCELLED)
        self.assertTrue(Notification.objects.filter(user=customer, title="Ticket cancelled").exists())

    def test_service_catalog_search_and_detail_only_show_active_offerings(self):
        self.service.description = "Replace a damaged SIM"
        self.service.save()
        response = self.client.get(reverse("services"), {"q": "damaged"})
        self.assertContains(response, self.service.name)
        self.assertEqual(self.client.get(reverse("service_detail", args=[self.service.pk])).status_code, 200)
        unavailable = Service.objects.create(name="Hidden service", is_active=False)
        self.assertEqual(self.client.get(reverse("service_detail", args=[unavailable.pk])).status_code, 404)

    def test_password_reset_uses_configured_email_backend(self):
        customer = CustomUser.objects.create_user(
            username="resetuser", password="Safe-test-pass-482!",
            email="reset@example.test", phone_number="0788000012",
        )
        with self.settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"):
            response = self.client.post(reverse("password_reset"), {"email": customer.email})
            self.assertRedirects(response, reverse("password_reset_done"))
            self.assertEqual(len(mail.outbox), 1)
            self.assertIn("password-reset/", mail.outbox[0].body)

    def test_staff_admin_catalog_is_available_only_to_staff(self):
        self.client.force_login(self.customer)
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.status_code, 302)
        admin = get_user_model().objects.create_superuser(
            username="admincatalog", password="Safe-test-pass-482!",
            email="admincatalog@example.test", phone_number="0788000013",
        )
        self.client.force_login(admin)
        self.assertEqual(self.client.get(reverse("admin:Digital_tickets_service_changelist")).status_code, 200)
