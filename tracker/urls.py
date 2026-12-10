from django.conf import settings
from django.urls import path, reverse_lazy
from django.views.generic import TemplateView

from . import views
from .forms import AllowanceForm, CDSForm, ClearanceForm
from .models import AllowanceRecord, CDSAttendance, ClearanceRecord

# One config per record type -> list / add / edit / delete URLs.
SECTIONS = [
    dict(slug="allowance", icon="💰", blurb="Every monthly payment, at a glance.", status_col=2, label="Allowance", model=AllowanceRecord, form=AllowanceForm,
         columns=["Month", "Amount", "Status", "Date received", "Note"]),
    dict(slug="clearance", icon="✅", blurb="Your monthly clearance dates and sign-offs.", status_col=2, label="Clearance", model=ClearanceRecord, form=ClearanceForm,
         columns=["Month", "Due date", "Status", "Completed", "Note"]),
    dict(slug="cds", icon="📅", blurb="Your Community Development Service attendance.", status_col=1, label="CDS", model=CDSAttendance, form=CDSForm,
         columns=["Date", "Attendance", "Note"]),
]

urlpatterns = [
    path("", views.landing, name="landing"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("privacy/", TemplateView.as_view(template_name="privacy.html",
         extra_context={"contact_email": settings.CONTACT_EMAIL}), name="privacy"),
]

for s in SECTIONS:
    slug, success = s["slug"], reverse_lazy(f"{s['slug']}-list")
    ctx = {"label": s["label"], "columns": s["columns"], "slug": slug,
           "icon": s["icon"], "blurb": s["blurb"], "status_col": s["status_col"]}
    urlpatterns += [
        path(f"{slug}/", views.OwnedList.as_view(model=s["model"], extra_context=ctx), name=f"{slug}-list"),
        path(f"{slug}/add/", views.OwnedCreate.as_view(
            model=s["model"], form_class=s["form"], success_url=success, extra_context=ctx), name=f"{slug}-add"),
        path(f"{slug}/<int:pk>/edit/", views.OwnedUpdate.as_view(
            model=s["model"], form_class=s["form"], success_url=success, extra_context=ctx), name=f"{slug}-edit"),
        path(f"{slug}/<int:pk>/delete/", views.OwnedDelete.as_view(
            model=s["model"], success_url=success, extra_context=ctx), name=f"{slug}-delete"),
    ]
