from modeltranslation.translator import TranslationOptions, register

from .models import Guide, GuideSource, GuideStep


@register(Guide)
class GuideTR(TranslationOptions):
    fields = ("title", "summary", "you_need", "cost_and_time", "where")


@register(GuideStep)
class GuideStepTR(TranslationOptions):
    fields = ("title", "details")


@register(GuideSource)
class GuideSourceTR(TranslationOptions):
    fields = ("label",)
