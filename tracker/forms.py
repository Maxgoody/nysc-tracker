from django import forms

from .models import AllowanceRecord, CDSAttendance, ClearanceRecord

DATE = lambda: forms.DateInput(attrs={"type": "date"})  # noqa: E731


class _OwnedForm(forms.ModelForm):
    """Base form: the view injects `profile`; it never appears on the page.

    Also normalises `month` to the 1st and validates uniqueness per profile,
    since `profile` is excluded from the form and Django can't check it itself.
    """

    unique_field = "month"
    unique_message = "You already have an entry for that month."

    def __init__(self, *args, profile=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.profile = profile

    def clean(self):
        cleaned = super().clean()
        value = cleaned.get(self.unique_field)
        if value is not None:
            if self.unique_field == "month":
                value = value.replace(day=1)
                cleaned["month"] = value
            qs = self._meta.model.objects.filter(profile=self.profile, **{self.unique_field: value})
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                self.add_error(self.unique_field, self.unique_message)
        return cleaned

    def save(self, commit=True):
        self.instance.profile = self.profile
        return super().save(commit)


class AllowanceForm(_OwnedForm):
    class Meta:
        model = AllowanceRecord
        exclude = ("profile",)
        widgets = {"month": DATE(), "date_received": DATE()}


class ClearanceForm(_OwnedForm):
    class Meta:
        model = ClearanceRecord
        exclude = ("profile",)
        widgets = {"month": DATE(), "due_date": DATE(), "completed_date": DATE()}


class CDSForm(_OwnedForm):
    unique_field = "date"
    unique_message = "You already logged that date."

    class Meta:
        model = CDSAttendance
        exclude = ("profile",)
        widgets = {"date": DATE()}
