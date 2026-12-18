from modeltranslation.translator import TranslationOptions, register

from .models import Resource, TeamMember, Vacancy


@register(TeamMember)
class TeamMemberTR(TranslationOptions):
    fields = ("role", "bio", "location")


@register(Resource)
class ResourceTR(TranslationOptions):
    fields = ("name", "description")


@register(Vacancy)
class VacancyTR(TranslationOptions):
    fields = ("title", "description")
