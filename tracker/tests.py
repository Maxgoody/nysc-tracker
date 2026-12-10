import re
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from accounts.models import get_profile

from .models import AllowanceRecord, CDSAttendance, ClearanceRecord


class TrackerTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", password="pw-12345-xyz")
        self.bob = User.objects.create_user("bob", password="pw-12345-xyz")
        self.client.login(username="alice", password="pw-12345-xyz")

    def test_landing_is_public(self):
        self.client.logout()
        r = self.client.get(reverse("landing"))
        self.assertContains(r, "Service and Humility")

    def test_auth_pages_styled_and_show_errors(self):
        self.client.logout()
        self.assertContains(self.client.get(reverse("login")), "auth.css")
        self.assertContains(self.client.get(reverse("signup")), "Create account")
        r = self.client.post(reverse("login"), {"username": "nobody", "password": "wrong"})
        self.assertContains(r, "alert-g")

    def test_signup_requires_unique_email(self):
        self.client.logout()
        User.objects.create_user("dave", "dup@example.com", "pw-12345-xyz")
        r = self.client.post(reverse("signup"), {"username": "erin", "email": "DUP@example.com",
                             "password1": "Str0ng-pass-99", "password2": "Str0ng-pass-99"})
        self.assertContains(r, "already exists")
        self.assertFalse(User.objects.filter(username="erin").exists())

    def test_password_reset_flow(self):
        self.client.logout()
        self.alice.email = "alice@example.com"
        self.alice.save()
        self.assertContains(self.client.get(reverse("password_reset")), "Reset password")
        r = self.client.post(reverse("password_reset"), {"email": "alice@example.com"})
        self.assertRedirects(r, reverse("password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)
        link = re.search(r"https?://[^/\s]+(/\S+)", mail.outbox[0].body).group(1)
        r = self.client.get(link, follow=True)
        self.assertContains(r, "Choose a new password")
        r = self.client.post(r.redirect_chain[-1][0], {"new_password1": "Brand-new-pw-77", "new_password2": "Brand-new-pw-77"})
        self.assertRedirects(r, reverse("password_reset_complete"))
        self.assertTrue(self.client.login(username="alice", password="Brand-new-pw-77"))

    def test_privacy_page_and_custom_404(self):
        self.client.logout()
        self.assertContains(self.client.get(reverse("privacy")), "official NYSC platform")
        r = self.client.get("/definitely-not-a-page/")
        self.assertContains(r, "Page not found", status_code=404)

    def test_pages_require_login(self):
        self.client.logout()
        for name in ["dashboard", "allowance-list", "clearance-list", "cds-list", "profile"]:
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 302, name)
            self.assertIn("/accounts/login/", r["Location"])

    def test_all_pages_render(self):
        for name in ["dashboard", "allowance-list", "allowance-add", "clearance-list",
                     "clearance-add", "cds-list", "cds-add", "profile"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_signup_creates_profile_and_logs_in(self):
        self.client.logout()
        r = self.client.post(reverse("signup"), {
            "username": "carol", "email": "carol@example.com", "password1": "Str0ng-pass-99", "password2": "Str0ng-pass-99"})
        self.assertRedirects(r, reverse("profile"))
        self.assertTrue(User.objects.get(username="carol").corpsprofile)

    def test_create_allowance_normalises_month_and_blocks_duplicates(self):
        data = {"month": "2026-03-17", "amount": "77000", "status": "received", "date_received": "2026-03-25", "note": ""}
        self.assertRedirects(self.client.post(reverse("allowance-add"), data), reverse("allowance-list"))
        rec = AllowanceRecord.objects.get()
        self.assertEqual(rec.month, date(2026, 3, 1))
        self.assertEqual(rec.profile, get_profile(self.alice))
        r = self.client.post(reverse("allowance-add"), {**data, "month": "2026-03-02"})
        self.assertEqual(r.status_code, 200)  # form re-rendered with error
        self.assertEqual(AllowanceRecord.objects.count(), 1)

    def test_users_cannot_see_or_touch_each_others_data(self):
        bob_rec = AllowanceRecord.objects.create(
            profile=get_profile(self.bob), month=date(2026, 3, 1), amount=77000, status="received")
        self.assertNotContains(self.client.get(reverse("allowance-list")), "March 2026")
        self.assertEqual(self.client.get(reverse("allowance-edit", args=[bob_rec.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("allowance-delete", args=[bob_rec.pk])).status_code, 404)
        self.assertTrue(AllowanceRecord.objects.filter(pk=bob_rec.pk).exists())

    def test_edit_and_delete_own_record(self):
        rec = CDSAttendance.objects.create(profile=get_profile(self.alice), date=date(2026, 4, 1), attended=True)
        self.client.post(reverse("cds-edit", args=[rec.pk]), {"date": "2026-04-01", "note": "left early"})
        rec.refresh_from_db()
        self.assertFalse(rec.attended)
        self.assertEqual(rec.note, "left early")
        self.client.post(reverse("cds-delete", args=[rec.pk]))
        self.assertFalse(CDSAttendance.objects.exists())

    def test_dashboard_numbers_and_alerts(self):
        p = get_profile(self.alice)
        p.service_start = date.today() - timedelta(days=100)
        p.service_end = date.today() + timedelta(days=100)
        p.save()
        today = date.today()
        AllowanceRecord.objects.create(profile=p, month=today.replace(day=1), amount=77000, status="received")
        ClearanceRecord.objects.create(profile=p, month=today.replace(day=1), due_date=today - timedelta(days=2))
        CDSAttendance.objects.create(profile=p, date=today, attended=True)
        CDSAttendance.objects.create(profile=p, date=today - timedelta(days=7), attended=False)
        r = self.client.get(reverse("dashboard"))
        self.assertEqual(r.context["total_received"], 77000)
        self.assertEqual(r.context["cds_percent"], 50)
        self.assertEqual(p.progress_percent, 50)
        self.assertEqual(p.days_left, 100)
        self.assertTrue(any("overdue" in text for _, text in r.context["alerts"]))
