from django.contrib import admin
from modeltranslation.admin import TabbedTranslationAdmin, TranslationTabularInline
from unfold.admin import ModelAdmin, TabularInline

from .models import Survey, SurveyQuestion, SurveyResponse


class QuestionInline(TabularInline, TranslationTabularInline):
    model = SurveyQuestion
    extra = 1


@admin.register(Survey)
class SurveyAdmin(ModelAdmin, TabbedTranslationAdmin):
    list_display = ("title", "kind", "is_active", "open_to_learners", "n_responses")
    prepopulated_fields = {"slug": ("title_en",)}
    inlines = [QuestionInline]

    @admin.display(description="responses")
    def n_responses(self, obj):
        return obj.responses.count()


@admin.register(SurveyResponse)
class SurveyResponseAdmin(ModelAdmin):
    list_display = ("survey", "user", "created_at")
    list_filter = ("survey",)
