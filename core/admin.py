from django.contrib import admin
from modeltranslation.admin import TabbedTranslationAdmin
from unfold.admin import ModelAdmin

from .models import Feedback, Resource, TeamMember, Vacancy


@admin.register(TeamMember)
class TeamMemberAdmin(ModelAdmin, TabbedTranslationAdmin):
    list_display = ("name", "role", "location", "order")
    list_editable = ("order",)


@admin.register(Resource)
class ResourceAdmin(ModelAdmin, TabbedTranslationAdmin):
    list_display = ("name", "category", "city", "has_logo", "is_published")
    list_filter = ("category", "is_published")
    search_fields = ("name", "description")

    @admin.display(description="logo", boolean=True)
    def has_logo(self, obj):
        return bool(obj.logo)


@admin.register(Vacancy)
class VacancyAdmin(ModelAdmin, TabbedTranslationAdmin):
    list_display = ("title", "employer", "city", "closes_on", "is_published")
    list_filter = ("is_published",)


@admin.register(Feedback)
class FeedbackAdmin(ModelAdmin):
    list_display = ("message", "email", "rating", "name", "created_at", "acknowledged_at", "is_handled")
    list_filter = ("is_handled", "rating")
    search_fields = ("message", "email", "name")
    list_editable = ("is_handled",)
    readonly_fields = ("name", "email", "rating", "message", "page", "created_at", "acknowledged_at")
