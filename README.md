# NYSC Allowance & PPA Tracker

A Django web app for corps members to track their monthly allowance, clearance dates,
CDS attendance and service progress. Each user only ever sees their own records.

## Run locally

```bash
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser   # optional, for /admin/
python manage.py runserver
```

Open http://127.0.0.1:8000, sign up, then fill in your service details on the Profile page.
Locally it uses SQLite. To use PostgreSQL set `DATABASE_URL=postgres://user:pass@host:5432/dbname`.

## Run the tests

```bash
python manage.py test
```

## Deploy on Render

1. Push this folder to GitHub.
2. In Render choose **New > Blueprint** and select the repo. `render.yaml` creates the web service and a PostgreSQL database.
3. Render runs `build.sh` (install, collectstatic, migrate) and starts gunicorn.

## Email (password reset)

Locally, reset emails print in the terminal. In production set `EMAIL_HOST`, `EMAIL_HOST_USER`,
`EMAIL_HOST_PASSWORD` (and optionally `EMAIL_PORT`, `DEFAULT_FROM_EMAIL`) from any SMTP provider,
plus `CONTACT_EMAIL` to show a contact address on the Privacy & Terms page.

## Layout

```
config/      settings and root URLs
accounts/    signup/login, CorpsProfile (state code, PPA, service dates, CDS group/day)
tracker/     AllowanceRecord, ClearanceRecord, CDSAttendance, dashboard, CRUD views
templates/   Bootstrap 5 templates
```

## Ideas for next versions

- Email or WhatsApp reminders before clearance and CDS days
- Export allowance history to PDF or CSV
- Charts for allowance and CDS attendance over the service year
- Shared views for CDS group leaders or PPA supervisors
- REST API (Django REST Framework) for a Flutter mobile client
