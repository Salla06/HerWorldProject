import json

from django import forms
from django.contrib import admin, messages
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TabbedTranslationAdmin, TranslationStackedInline, TranslationTabularInline
from unfold.admin import ModelAdmin, StackedInline, TabularInline
from unfold.decorators import action
from unfold.widgets import UnfoldAdminFileFieldWidget, UnfoldBooleanWidget

from .course_files import CourseFileError, import_courses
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


class CourseFileForm(forms.Form):
    MAX_BYTES = 5 * 1024 * 1024

    file = forms.FileField(label="Course file (.json)", widget=UnfoldAdminFileFieldWidget)
    replace_drafts = forms.BooleanField(
        label="Replace the drafts that are already on the site", required=False, widget=UnfoldBooleanWidget,
        help_text="Changes made to these drafts in the admin are lost. Published courses are never replaced.")

    def clean_file(self):
        upload = self.cleaned_data["file"]
        if upload.size > self.MAX_BYTES:
            raise forms.ValidationError("This file is larger than 5 MB.")
        try:
            return json.loads(upload.read().decode("utf-8"))
        except (ValueError, RecursionError):  # not JSON, or not UTF-8
            raise forms.ValidationError("This file cannot be read. Choose the .json file as you received it.")


def preview_link(obj):
    """Opens the page as learners will see it. Drafts open for team accounts only (learning/access.py)."""
    return format_html('<a href="{}" target="_blank" rel="noopener">{}</a>', obj.get_absolute_url(),
                       "Open" if obj.is_published else "Preview")


@admin.register(Track)
class TrackAdmin(ModelAdmin, TabbedTranslationAdmin):
    list_display = ("title", "is_published", "page", "category", "level", "required_quiz", "step", "order", "required_for_certificate",
                    "counts_for_academy")
    list_filter = ("category", "level", "is_published")
    list_select_related = ("level", "required_quiz")
    list_editable = ("order", "is_published")
    prepopulated_fields = {"slug": ("title_en",)}
    inlines = [ActivityInline]
    actions_list = ["import_file"]

    @admin.display(description=_("page"))
    def page(self, obj):
        return preview_link(obj)

    def has_import_permission(self, request):
        # Replacing a draft deletes it first, so the page asks for both rights.
        return self.has_add_permission(request) and self.has_delete_permission(request)

    @action(description="Import courses", url_path="import-courses", permissions=["import"])
    def import_file(self, request):
        """Upload a course file. The courses arrive as drafts, for the team to read before publishing."""
        form = CourseFileForm(request.POST or None, request.FILES or None)
        problems = []
        if request.method == "POST" and form.is_valid():
            try:
                created, skipped = import_courses(form.cleaned_data["file"], form.cleaned_data["replace_drafts"])
            except CourseFileError as error:
                problems = error.problems
            else:
                if created:
                    messages.success(request, "Added as drafts: " + ", ".join(t.title_en for t in created)
                                     + ". Use “Preview” to read them, then tick “published”.")
                for title, reason in skipped:
                    messages.warning(request, f"“{title}” was left alone: {reason}.")
                return redirect(reverse("admin:learning_track_changelist"))
        return render(request, "admin/learning/import_courses.html", {
            **self.admin_site.each_context(request), "title": "Import courses", "form": form,
            "problems": problems[:20], "more_problems": max(0, len(problems) - 20), "opts": self.model._meta})


class QuestionInline(StackedInline, TranslationStackedInline):
    model = Question
    fields = ("order", "scene_title", "image", "image_alt", "character", "character_line", "prompt", "explanation")
    extra = 0
    show_change_link = True


@admin.register(Activity)
class ActivityAdmin(ModelAdmin, TabbedTranslationAdmin):
    list_display = ("title", "track", "kind", "order", "minutes", "is_published", "page")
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

    @admin.display(description=_("page"))
    def page(self, obj):
        return preview_link(obj)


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
