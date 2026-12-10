from datetime import date

from django.db import models

from accounts.models import CorpsProfile


def _d(value):
    return value.strftime("%d %b %Y") if value else "-"


class AllowanceRecord(models.Model):
    class Status(models.TextChoices):
        EXPECTED = "expected", "Expected"
        RECEIVED = "received", "Received"
        DELAYED = "delayed", "Delayed"

    profile = models.ForeignKey(CorpsProfile, on_delete=models.CASCADE, related_name="allowances")
    month = models.DateField(help_text="Any date in the month this allowance is for")
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.EXPECTED)
    date_received = models.DateField(null=True, blank=True)
    note = models.CharField(max_length=250, blank=True)

    class Meta:
        ordering = ["-month"]
        constraints = [models.UniqueConstraint(fields=["profile", "month"], name="one_allowance_per_month")]

    def __str__(self):
        return f"Allowance {self.month:%b %Y}"

    @property
    def cells(self):
        return [self.month.strftime("%B %Y"), f"\u20a6{self.amount:,.2f}", self.get_status_display(),
                _d(self.date_received), self.note]


class ClearanceRecord(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        DONE = "done", "Done"
        MISSED = "missed", "Missed"

    profile = models.ForeignKey(CorpsProfile, on_delete=models.CASCADE, related_name="clearances")
    month = models.DateField(help_text="Any date in the month this clearance is for")
    due_date = models.DateField()
    completed_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    note = models.CharField(max_length=250, blank=True)

    class Meta:
        ordering = ["-due_date"]
        constraints = [models.UniqueConstraint(fields=["profile", "month"], name="one_clearance_per_month")]

    def __str__(self):
        return f"Clearance {self.month:%b %Y}"

    @property
    def is_overdue(self):
        return self.status == self.Status.PENDING and self.due_date < date.today()

    @property
    def cells(self):
        return [self.month.strftime("%B %Y"), _d(self.due_date), self.get_status_display(),
                _d(self.completed_date), self.note]


class CDSAttendance(models.Model):
    profile = models.ForeignKey(CorpsProfile, on_delete=models.CASCADE, related_name="cds_sessions")
    date = models.DateField()
    attended = models.BooleanField(default=True)
    note = models.CharField(max_length=250, blank=True)

    class Meta:
        ordering = ["-date"]
        verbose_name = "CDS attendance"
        verbose_name_plural = "CDS attendance"
        constraints = [models.UniqueConstraint(fields=["profile", "date"], name="one_cds_entry_per_day")]

    def __str__(self):
        return f"CDS {self.date:%d %b %Y}"

    @property
    def cells(self):
        return [_d(self.date), "Attended" if self.attended else "Missed", self.note]
