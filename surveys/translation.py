from modeltranslation.translator import TranslationOptions, register

from .models import Survey, SurveyQuestion


@register(Survey)
class SurveyTR(TranslationOptions):
    fields = ("title", "intro")


@register(SurveyQuestion)
class SurveyQuestionTR(TranslationOptions):
    fields = ("text",)
