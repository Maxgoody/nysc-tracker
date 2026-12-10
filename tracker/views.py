from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum
from django.shortcuts import render
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from accounts.models import get_profile

from .models import AllowanceRecord, CDSAttendance, ClearanceRecord


class OwnedMixin(LoginRequiredMixin):
    """Every query is scoped to the logged-in user's profile."""

    template_name = "tracker/form.html"

    def get_queryset(self):
        return self.model.objects.filter(profile=get_profile(self.request.user))



class ProfileFormMixin:
    """Hands the owner's profile to the model form and confirms the save."""

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["profile"] = get_profile(self.request.user)
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Saved.")
        return super().form_valid(form)


class OwnedList(OwnedMixin, ListView):
    template_name = "tracker/list.html"


class OwnedCreate(ProfileFormMixin, OwnedMixin, CreateView):
    pass


class OwnedUpdate(ProfileFormMixin, OwnedMixin, UpdateView):
    pass


class OwnedDelete(OwnedMixin, DeleteView):
    template_name = "tracker/confirm_delete.html"

    def form_valid(self, form):
        messages.success(self.request, "Deleted.")
        return super().form_valid(form)


def landing(request):
    return render(request, "landing.html")


@login_required
def dashboard(request):
    profile = get_profile(request.user)
    today = date.today()
    alerts = []

    allowances = profile.allowances.all()
    received = allowances.filter(status="received")
    total_received = received.aggregate(t=Sum("amount"))["t"] or 0
    this_month = allowances.filter(month__year=today.year, month__month=today.month).first()
    delayed_count = allowances.filter(status="delayed").count()
    if delayed_count:
        alerts.append(("warning", f"{delayed_count} allowance payment(s) marked as delayed."))

    pending = profile.clearances.filter(status="pending").order_by("due_date")
    for c in pending:
        if c.due_date < today:
            alerts.append(("danger", f"Clearance for {c.month:%B %Y} is overdue (was due {c.due_date:%d %b})."))
        elif c.due_date <= today + timedelta(days=7):
            alerts.append(("warning", f"Clearance for {c.month:%B %Y} is due in {(c.due_date - today).days} day(s)."))

    if profile.cds_day is not None:
        if today.weekday() == profile.cds_day:
            alerts.append(("info", "CDS is today."))
        elif (today + timedelta(days=1)).weekday() == profile.cds_day:
            alerts.append(("info", "CDS is tomorrow."))

    cds_total = profile.cds_sessions.count()
    cds_attended = profile.cds_sessions.filter(attended=True).count()
    cds_percent = round(cds_attended / cds_total * 100) if cds_total else None

    hour = timezone.localtime().hour
    greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"
    pct = profile.progress_percent or 0
    last = list(allowances.order_by("-month")[:6])[::-1]
    top = max((float(a.amount) for a in last), default=0)
    chart = [{"label": a.month.strftime("%b"), "amount": a.amount, "status": a.status,
              "h": max(8, round(float(a.amount) / top * 100)) if top else 8} for a in last]
    setup_missing = [label for label, ok in [
        ("Service dates", profile.service_start and profile.service_end),
        ("PPA details", profile.ppa_name),
        ("CDS group and day", profile.cds_group and profile.cds_day is not None)] if not ok]

    return render(request, "tracker/dashboard.html", {
        "profile": profile, "alerts": alerts, "greeting": greeting,
        "name": request.user.first_name or request.user.username,
        "pct": pct, "ring": round(339.29 * (1 - pct / 100), 1),
        "total_received": total_received, "received_count": received.count(),
        "this_month": this_month, "next_clearance": pending.first(), "upcoming": pending[:3],
        "recent_cds": profile.cds_sessions.all()[:5], "chart": chart, "setup_missing": setup_missing,
        "cds_total": cds_total, "cds_attended": cds_attended, "cds_percent": cds_percent,
    })
