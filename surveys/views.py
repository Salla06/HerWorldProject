from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _

from accounts.security import safe_next

from .models import Survey, SurveyAnswer, SurveyQuestion, SurveyResponse
from .registration import questionnaire_to_fill


def build_form(survey, data=None):
    form = forms.Form(data)
    for q in survey.questions.all():
        name = f"q{q.id}"
        if q.kind == SurveyQuestion.Kind.TEXT:
            field = forms.CharField(label=q.text, required=q.is_required,
                                    widget=forms.Textarea(attrs={"rows": 3}))
        else:
            field = forms.ChoiceField(label=q.text, choices=q.options(), widget=forms.RadioSelect,
                                      required=q.is_required,
                                      error_messages={"required": _("Please choose an answer.")})
            field.scale = q.kind == SurveyQuestion.Kind.SCALE
        form.fields[name] = field
    return form


@login_required
def take_survey(request, slug):
    survey = get_object_or_404(Survey, slug=slug, is_active=True)
    if SurveyResponse.objects.filter(survey=survey, user=request.user).exists():
        messages.info(request, _("You have already answered this questionnaire. Thank you!"))
        return redirect("learning:path")
    registering = questionnaire_to_fill(request.user) == survey
    form = build_form(survey, request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            # get_or_create: a double tap on the button sends the form twice.
            response, created = SurveyResponse.objects.get_or_create(survey=survey, user=request.user)
            if created:
                SurveyAnswer.objects.bulk_create([
                    SurveyAnswer(response=response, question=q, value=form.cleaned_data.get(f"q{q.id}") or "")
                    for q in survey.questions.all()
                ])
        if registering and request.user.application_status == request.user.Application.PENDING:
            messages.success(request, _("Thank you! Your application is now with the HERworld team."))
        else:
            messages.success(request, _("Thank you! Your answers help us improve HERworld."))
        return redirect(safe_next(request) or "learning:path")
    return render(request, "surveys/take.html", {
        "survey": survey, "form": form, "registering": registering, "next": safe_next(request) or "",
        "has_optional": any(not f.required for f in form.fields.values()),
    })
