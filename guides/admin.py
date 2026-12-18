from django.contrib import admin
from modeltranslation.admin import TabbedTranslationAdmin, TranslationStackedInline, TranslationTabularInline
from unfold.admin import ModelAdmin, StackedInline, TabularInline

from .models import Guide, GuideSource, GuideStep


class StepInline(StackedInline, TranslationStackedInline):
    model = GuideStep
    extra = 1


class SourceInline(TabularInline, TranslationTabularInline):
    model = GuideSource
    extra = 1


@admin.register(Guide)
class GuideAdmin(ModelAdmin, TabbedTranslationAdmin):
    list_display = ("title", "category", "last_checked", "checked_by", "is_published")
    list_filter = ("category", "is_published")
    search_fields = ("title", "summary")
    prepopulated_fields = {"slug": ("title_en",)}
    inlines = [StepInline, SourceInline]
