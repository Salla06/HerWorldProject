from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline

from .models import MentorRequest, MentorSession, Referral


class SessionInline(TabularInline):
    model = MentorSession
    extra = 1


@admin.register(MentorRequest)
class MentorRequestAdmin(ModelAdmin):
    list_display = ("user", "topic", "preferred_contact", "status", "mentor", "created_at")
    list_filter = ("status", "topic")
    list_editable = ("status",)
    search_fields = ("user__display_name", "message")
    autocomplete_fields = ("user",)
    inlines = [SessionInline]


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
