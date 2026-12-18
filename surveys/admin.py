from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TabbedTranslationAdmin, TranslationTabularInline
from unfold.admin import ModelAdmin, TabularInline

from .exports import answers_csv
from .models import Survey, SurveyAnswer, SurveyQuestion, SurveyResponse


class QuestionInline(TabularInline, TranslationTabularInline):
    model = SurveyQuestion
    extra = 1


@admin.register(Survey)
class SurveyAdmin(ModelAdmin, TabbedTranslationAdmin):
    list_display = ("title", "kind", "is_active", "open_to_learners", "n_responses")
    prepopulated_fields = {"slug": ("title_en",)}
    inlines = [QuestionInline]

    @admin.display(description=_("responses"))
    def n_responses(self, obj):
        return obj.responses.count()


class AnswerInline(TabularInline):
    """The answers of one response, read-only: the team reads them, nobody edits them."""

    model = SurveyAnswer
    fields = ("question_text", "question_kind", "answer")
    readonly_fields = fields
    extra = 0
    can_delete = False
    verbose_name = _("answer")
    verbose_name_plural = _("answers")

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("question").order_by("question__order", "question__id")

    # Seeing a response means seeing its answers (no separate "answer" permission to manage).
    def has_view_permission(self, request, obj=None):
        return request.user.has_perm("surveys.view_surveyresponse")

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    @admin.display(description=_("question"))
    def question_text(self, obj):
        return obj.question.text

    @admin.display(description=_("answer type"))
    def question_kind(self, obj):
        return obj.question.get_kind_display()

    @admin.display(description=_("answer"))
    def answer(self, obj):
        if not obj.value:
            return "-"  # questions are optional
        if obj.question.kind == SurveyQuestion.Kind.YESNO:
            return {"yes": _("Yes"), "no": _("No")}.get(obj.value, obj.value)
        return obj.value


@admin.register(SurveyResponse)
class SurveyResponseAdmin(ModelAdmin):
    list_display = ("survey", "user", "created_at", "n_answered")
    list_filter = ("survey", "survey__kind", "user__cohort")
    search_fields = ("user__display_name",)
    date_hierarchy = "created_at"
    fields = ("survey", "user", "created_at")
    readonly_fields = fields
    inlines = [AnswerInline]
    actions = ["export_answers"]

    @admin.action(description=_("Export answers of selected responses (anonymous CSV)"),
                  permissions=["view"])
    def export_answers(self, request, queryset):
        return answers_csv(queryset)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("survey", "user")

    def has_add_permission(self, request):
        return False  # responses come only from learners

    def has_change_permission(self, request, obj=None):
        return False

    @admin.display(description=_("questions answered"))
    def n_answered(self, obj):
        return obj.answers.exclude(value="").count()
