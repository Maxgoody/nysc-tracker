from datetime import date

from django.conf import settings
from django.db import models


class CorpsProfile(models.Model):
    WEEKDAYS = [
        (0, "Monday"), (1, "Tuesday"), (2, "Wednesday"), (3, "Thursday"),
        (4, "Friday"), (5, "Saturday"), (6, "Sunday"),
    ]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="corpsprofile")
    state_code = models.CharField(max_length=20, blank=True, help_text="e.g. LA/26B/1234")
    batch = models.CharField(max_length=10, blank=True, help_text="e.g. 2026 Batch B")
    stream = models.CharField(max_length=10, blank=True)
    service_start = models.DateField(null=True, blank=True, help_text="Date you were sworn in / started service")
    service_end = models.DateField(null=True, blank=True, help_text="Expected passing-out date")
    ppa_name = models.CharField("PPA name", max_length=150, blank=True)
    ppa_address = models.CharField("PPA address", max_length=250, blank=True)
    cds_group = models.CharField("CDS group", max_length=100, blank=True)
    cds_day = models.PositiveSmallIntegerField("CDS day", choices=WEEKDAYS, null=True, blank=True)

    def __str__(self):
        return self.state_code or self.user.get_username()

    @property
    def days_left(self):
        if not self.service_end:
            return None
        return max((self.service_end - date.today()).days, 0)

    @property
    def progress_percent(self):
        if not (self.service_start and self.service_end):
            return None
        total = (self.service_end - self.service_start).days
        if total <= 0:
            return None
        done = (date.today() - self.service_start).days
        return min(max(round(done / total * 100), 0), 100)


def get_profile(user):
    """Return the user's profile, creating an empty one if it's missing."""
    profile, _ = CorpsProfile.objects.get_or_create(user=user)
    return profile
