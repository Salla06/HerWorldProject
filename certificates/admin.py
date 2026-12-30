from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import Certificate


@admin.register(Certificate)
class CertificateAdmin(ModelAdmin):
    list_display = ("name_on_certificate", "kind", "code", "issued_on", "is_revoked")
    search_fields = ("name_on_certificate", "code")
    list_filter = ("kind", "is_revoked")
    readonly_fields = ("code",)
