from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TabbedTranslationAdmin, TranslationStackedInline, TranslationTabularInline
from unfold.admin import ModelAdmin, StackedInline, TabularInline

from .models import Activity, Attempt, Choice, Level, MinecraftSession, Question, Track
from .progress import record_completion


class ActivityInline(TabularInline, TranslationTabularInline):
    model = Activity
    fields = ("order", "kind", "title", "slug", "minutes", "is_published")
    extra = 0
    show_change_link = True
    prepopulated_fields = {"slug": ("title_en",)}


@admin.register(Level)
class LevelAdmin(ModelAdmin, TabbedTranslationAdmin):
    list_display = ("name", "pass_percent", "open_to_visitors", "order")
    prepopulated_fields = {"code": ("name_en",)}


@admin.register(Track)
class TrackAdmin(ModelAdmin, TabbedTranslationAdmin):
    list_display = ("title", "category", "level", "required_quiz", "step", "order", "required_for_certificate", "counts_for_academy",
                    "is_published")
    list_filter = ("category", "level", "is_published")
    list_select_related = ("level", "required_quiz")
    list_editable = ("order", "is_published")
    prepopulated_fields = {"slug": ("title_en",)}
    inlines = [ActivityInline]


class QuestionInline(StackedInline, TranslationStackedInline):
    model = Question
    fields = ("order", "scene_title", "image", "image_alt", "character", "character_line", "prompt", "explanation")
    extra = 0
    show_change_link = True


@admin.register(Activity)
class ActivityAdmin(ModelAdmin, TabbedTranslationAdmin):
    list_display = ("title", "track", "kind", "order", "minutes", "is_published")
    list_filter = ("track", "kind", "is_published")
    list_editable = ("order", "is_published")
    search_fields = ("title", "body")
    prepopulated_fields = {"slug": ("title_en",)}
    inlines = [QuestionInline]
    fieldsets = (
        (None, {"fields": ("track", "order", "kind", "title", "slug", "intro")}),
        (_("Content"), {"fields": ("body", "notice", "source_label", "source_url", "audio", "video_url", "minutes")}),
        (_("Settings"), {"fields": ("level", "script", "counts_for_certificate", "is_published")}),
    )


class ChoiceInline(TabularInline, TranslationTabularInline):
    model = Choice
    fields = ("order", "phrase", "text", "is_correct", "feedback")
    extra = 1


@admin.register(Question)
class QuestionAdmin(ModelAdmin, TabbedTranslationAdmin):
    list_display = ("__str__", "activity", "order")
    list_filter = ("activity__track", "activity")
    inlines = [ChoiceInline]


@admin.register(MinecraftSession)
class MinecraftSessionAdmin(ModelAdmin, TabbedTranslationAdmin):
    list_display = ("activity", "starts_at", "place", "capacity", "n_registered", "n_attended", "facilitator")
    list_filter = ("activity",)
    filter_horizontal = ("registered", "attended")

    @admin.display(description=_("registered"))
    def n_registered(self, obj):
        return obj.registered.count()

    @admin.display(description=_("attended"))
    def n_attended(self, obj):
        return obj.attended.count()

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        for user in form.instance.attended.all():
            record_completion(user, form.instance.activity, 1, 1)


@admin.register(Attempt)
class AttemptAdmin(ModelAdmin):
    list_display = ("user", "activity", "score", "total", "tries", "completed_at", "passed_at")
    list_filter = ("activity__track", "activity", "user__cohort")
    list_select_related = ("user", "activity")
    search_fields = ("user__display_name",)
