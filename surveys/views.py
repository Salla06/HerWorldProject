from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from .models import Survey, SurveyAnswer, SurveyQuestion, SurveyResponse

SCALE = [(str(i), str(i)) for i in range(1, 6)]
YESNO = [("yes", gettext_lazy("Yes")), ("no", gettext_lazy("No"))]


def build_form(survey, data=None):
    form = forms.Form(data)
    for q in survey.questions.all():
        name = f"q{q.id}"
        if q.kind == SurveyQuestion.Kind.SCALE:
            form.fields[name] = forms.ChoiceField(label=q.text, choices=SCALE, widget=forms.RadioSelect,
                                                  required=False)
            form.fields[name].scale = True
        elif q.kind == SurveyQuestion.Kind.YESNO:
            form.fields[name] = forms.ChoiceField(label=q.text, choices=YESNO, widget=forms.RadioSelect,
                                                  required=False)
        else:
            form.fields[name] = forms.CharField(label=q.text, required=False,
                                                widget=forms.Textarea(attrs={"rows": 3}))
    return form


@login_required
def take_survey(request, slug):
    survey = get_object_or_404(Survey, slug=slug, is_active=True)
    if SurveyResponse.objects.filter(survey=survey, user=request.user).exists():
        messages.info(request, _("You have already answered this questionnaire. Thank you!"))
        return redirect("learning:path")
    form = build_form(survey, request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            response = SurveyResponse.objects.create(survey=survey, user=request.user)
            SurveyAnswer.objects.bulk_create([
                SurveyAnswer(response=response, question=q, value=form.cleaned_data.get(f"q{q.id}") or "")
                for q in survey.questions.all()
            ])
        messages.success(request, _("Thank you! Your answers help us improve HERworld."))
        return redirect("learning:path")
    return render(request, "surveys/take.html", {"survey": survey, "form": form})
