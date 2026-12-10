from django.contrib import admin

from .models import CorpsProfile


@admin.register(CorpsProfile)
class CorpsProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "state_code", "batch", "ppa_name", "cds_group")
    search_fields = ("user__username", "state_code", "ppa_name")
