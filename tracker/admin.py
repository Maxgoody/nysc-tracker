from django.contrib import admin

from .models import AllowanceRecord, CDSAttendance, ClearanceRecord

admin.site.register(AllowanceRecord)
admin.site.register(ClearanceRecord)
admin.site.register(CDSAttendance)
