from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _

from .models import MentorRequest


class MentorRequestForm(forms.ModelForm):
    class Meta:
        model = MentorRequest
        fields = ["topic", "preferred_contact", "message"]
        widgets = {
            "topic": forms.RadioSelect,
            "message": forms.Textarea(attrs={"rows": 4}),
        }


@login_required
def request_mentor(request):
    if not request.user.is_participant:
        # Mentors are matched with women in the pilot group only (owner's decision, 20 Dec 2026).
        return render(request, "mentoring/request.html", {"not_in_pilot": True})
    open_request = MentorRequest.objects.filter(
        user=request.user, status__in=[MentorRequest.Status.NEW, MentorRequest.Status.MATCHED]
    ).first()
    form = MentorRequestForm(request.POST or None)
    if request.method == "POST" and not open_request and form.is_valid():
        req = form.save(commit=False)
        req.user = request.user
        req.save()
        messages.success(request, _("Thank you! A team member will contact you within 3 working days."))
        return redirect("learning:path")
    return render(request, "mentoring/request.html", {"form": form, "open_request": open_request})
