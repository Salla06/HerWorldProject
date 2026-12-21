from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from learning.progress import certificate_progress, is_certificate_ready

from .models import MentorRequest

# The three specialists she can ask for, with what each helps with (project lead's spec).
ROLES = [
    (MentorRequest.Topic.HR, gettext_lazy("Review my CV or practise an interview")),
    (MentorRequest.Topic.SOCIAL_WORKER, gettext_lazy("Find a service or prepare for an appointment")),
    (MentorRequest.Topic.TEACHER, gettext_lazy("Choose a course or plan my studies")),
]


@login_required
def request_mentor(request):
    """Mentor request as the project lead designed it, with a record kept for the team.

    Unlocked once she is an accepted participant and has finished the 3 activities (same rule as the
    certificate). She picks a specialist; the site keeps a short record (who, which specialist, when:
    owner's decision 5, 20 Dec 2026) so the team can count requests for the pilot, then prepares an
    editable Instagram message. Nothing is sent from the site, and no message text is stored.
    """
    if not is_certificate_ready(request.user):
        done, needed = certificate_progress(request.user)
        return render(request, "mentoring/request.html", {"locked": True, "done": done, "needed": needed})

    open_request = MentorRequest.objects.filter(
        user=request.user, status__in=[MentorRequest.Status.NEW, MentorRequest.Status.MATCHED]
    ).first()
    valid = {str(value) for value, _label in ROLES}
    if request.method == "POST":
        role = request.POST.get("role")
        if role not in valid:
            messages.error(request, _("Choose who you would like to speak with."))
        elif open_request and open_request.status == MentorRequest.Status.MATCHED:
            pass  # a mentor is already assigned: the role can no longer change here
        elif open_request:
            open_request.topic = role
            open_request.save(update_fields=["topic"])
        else:
            MentorRequest.objects.create(user=request.user, topic=role,
                                         preferred_contact=MentorRequest.Contact.INSTAGRAM)
        return redirect("mentoring:request")

    dm = None
    if open_request:
        dm = _("Hello! I’m %(name)s. I completed HERworld and would like to speak with a specialist. "
               "My preference is %(role)s. Is someone available?") % {
            "name": request.user.display_name, "role": open_request.get_topic_display()}
    return render(request, "mentoring/request.html", {
        "roles": [(value, MentorRequest.Topic(value).label, what) for value, what in ROLES],
        "open_request": open_request, "dm": dm,
    })
