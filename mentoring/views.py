from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _

from learning.progress import area_progress, is_consultation_open

from .forms import ROLES, MentorRequestForm
from .models import MentorRequest


@login_required
def request_mentor(request):
    """Mentor request form on the site (owner's decision, 21 Dec 2026, replacing the Instagram message).

    Unlocked once she is an accepted participant and has done half of one course in each of the four areas
    (owner's decision, 31 Dec 2026). A woman whose request is already with the team always reaches it, even
    if the courses change later. She picks a specialist and may add a short message. The request is stored for the team, who see it in the admin (Mentor requests) and reply by email to her account address. While the
    request is still New she can change it; once a mentor is assigned it is read-only.
    """
    open_request = MentorRequest.objects.filter(
        user=request.user, status__in=[MentorRequest.Status.NEW, MentorRequest.Status.MATCHED]
    ).first()
    areas = area_progress(request.user)
    if not open_request and not is_consultation_open(request.user, areas):
        return render(request, "mentoring/request.html", {
            "locked": True, "areas": areas, "done": sum(1 for row in areas if row["halfway"]), "needed": len(areas)})
    editable = open_request is None or open_request.status == MentorRequest.Status.NEW
    initial = {"role": open_request.topic, "message": open_request.message} if open_request else None

    if request.method == "POST" and editable:
        form = MentorRequestForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            if open_request:
                open_request.topic, open_request.message = data["role"], data["message"]
                open_request.save(update_fields=["topic", "message"])
                messages.success(request, _("Your request has been updated."))
            else:
                MentorRequest.objects.create(user=request.user, topic=data["role"], message=data["message"],
                                             preferred_contact=MentorRequest.Contact.EMAIL)
                messages.success(request, _("Your request has been sent. The team will reply by email."))
            return redirect("mentoring:request")
    else:
        form = MentorRequestForm(initial=initial)

    return render(request, "mentoring/request.html", {
        "form": form, "editable": editable, "open_request": open_request,
        "roles": [(str(value), MentorRequest.Topic(value).label, what) for value, what in ROLES],
        "chosen": form["role"].value(),
    })
