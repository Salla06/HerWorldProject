from urllib.parse import quote

from django.contrib import admin
from django.utils.html import format_html
from unfold.admin import ModelAdmin, TabularInline

from .models import MentorRequest, MentorSession, Referral


class SessionInline(TabularInline):
    model = MentorSession
    extra = 1


@admin.register(MentorRequest)
class MentorRequestAdmin(ModelAdmin):
    """Since 21 Dec 2026 she sends the request through the site form; the team replies by email."""

    list_display = ("user", "topic", "status", "mentor", "created_at")
    list_filter = ("status", "topic")
    list_editable = ("status",)
    search_fields = ("user__display_name", "message")
    autocomplete_fields = ("user",)
    readonly_fields = ("reply_by_email", "created_at")
    fields = ("user", "reply_by_email", "topic", "message", "preferred_contact", "status", "mentor",
              "team_notes", "created_at")
    inlines = [SessionInline]

    @admin.display(description="Reply by email")
    def reply_by_email(self, obj):
        if not obj.pk or not obj.user.email:
            return "-"
        return format_html('<a href="mailto:{}?subject={}">{}</a>', obj.user.email,
                           quote("HERworld mentor request"), obj.user.email)


@admin.register(Referral)
class ReferralAdmin(ModelAdmin):
    list_display = ("user", "kind", "organisation", "date", "outcome", "outcome_date")
    list_filter = ("kind", "outcome")
    list_editable = ("outcome",)
    search_fields = ("user__display_name", "organisation")
    autocomplete_fields = ("user",)
    exclude = ("logged_by",)

    def save_model(self, request, obj, form, change):
        if not obj.logged_by_id:
            obj.logged_by = request.user
        super().save_model(request, obj, form, change)
