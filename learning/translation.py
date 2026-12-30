"""Which fields exist in every language (hy / ru / en)."""
from modeltranslation.translator import TranslationOptions, register

from .models import Activity, Choice, Level, MinecraftSession, Question, Track


@register(Level)
class LevelTR(TranslationOptions):
    fields = ("name",)


@register(Track)
class TrackTR(TranslationOptions):
    fields = ("title", "summary")


@register(Activity)
class ActivityTR(TranslationOptions):
    fields = ("title", "intro", "body", "notice", "source_label", "audio")


@register(Question)
class QuestionTR(TranslationOptions):
    fields = ("scene_title", "image_alt", "character", "prompt", "explanation")


@register(Choice)
class ChoiceTR(TranslationOptions):
    fields = ("text", "feedback")


@register(MinecraftSession)
class MinecraftSessionTR(TranslationOptions):
    fields = ("join_instructions",)
