# MyTurn

MyTurn is a Django digital queue app. Customers create an account and ticket, providers process tickets at assigned centres, and administrators maintain centres and staff. Tickets and notices are stored in the server database.

## Run locally on Windows

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. Existing Django installations can skip the environment creation and install the dependencies with `python -m pip install -r requirements.txt`.

Sign in at `/admin/` with the superuser and add active service centres. Create provider users with role `service_provider`, then add provider assignments. Customers can register at `/signup/`. Staff accounts can use the Django admin and the app administration summary.

## Production setup

Use a managed PostgreSQL database and a platform that supports Python web services (or another WSGI host). Install `requirements.txt`, set the environment, then run `python manage.py migrate`, `python manage.py collectstatic --noinput`, and start `gunicorn myturn.wsgi:application`.

Required production environment:

```text
DJANGO_DEBUG=false
DJANGO_SECRET_KEY=<a unique long random secret>
DJANGO_ALLOWED_HOSTS=<your-domain.example>
DATABASE_URL=postgresql://<user>:<password>@<host>:5432/<database>?sslmode=require
```

Keep database and secret values in the host's secret environment settings. Configure the provider's HTTPS support. HTTPS redirect, secure cookies, HSTS, host validation, and production static-file middleware are enabled when debug is false. If TLS terminates at a trusted proxy, configure forwarded-proto handling with that host before enabling the redirect.

Set `DJANGO_TIME_ZONE` if the deployment or service locations use a different timezone. `DJANGO_EMAIL_BACKEND` defaults to Django's console backend for development; production password-reset mail requires a real email backend, `DJANGO_DEFAULT_FROM_EMAIL`, `DJANGO_EMAIL_HOST`, `DJANGO_EMAIL_PORT`, `DJANGO_EMAIL_USE_TLS`, `DJANGO_EMAIL_USER`, and `DJANGO_EMAIL_PASSWORD`.

## First-run operations

1. Create a Django superuser.
2. Add only verified service-centre names, addresses, phone numbers, and typical service minutes in `/admin/`.
3. Create each provider as an active user with the `service_provider` role and assign the provider to the correct centres.
4. Check queue flows with separate customer and provider accounts before opening the site.
5. Configure database backups, domain, TLS, a real email provider, privacy/support content, and monitoring with your host.

## Scope and remaining integrations

Queue state and account notifications are database-backed and shared across signed-in devices. Queue screens refresh when the user reloads; real-time push/SMS delivery is not included. The estimated wait uses a centre-configured average service duration. Maps, identity verification, password-reset email delivery, and integrations with any telecom provider are not configured. Add those only after choosing providers and supplying valid credentials. Confirm authorization before using a third-party company's name or logo publicly.

Run `python manage.py check` and `python manage.py test` before deployment. Run `python manage.py check --deploy` with production environment values as part of the host setup.
