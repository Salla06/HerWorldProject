import json

from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.db import transaction
from django.db.models import F
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .forms import DeleteAccountForm, LoginForm, ProfileForm, RegisterForm
from .models import InviteCode, User


def _switch_language(request, response, lang):
    translation.activate(lang)
    response.set_cookie("django_language", lang, max_age=60 * 60 * 24 * 365, samesite="Lax")
    return response


def _localized(url_name, lang, **kwargs):
    with translation.override(lang):
        return reverse(url_name, kwargs=kwargs or None)


def register(request):
    if request.user.is_authenticated:
        return redirect("learning:path")
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            with transaction.atomic():
                user = User(
                    display_name=data["display_name"],
                    preferred_language=data["preferred_language"],
                    goal=data["goal"],
                    consent_at=timezone.now(),
                )
                if form.identifier_kind == "email":
                    user.email = data["identifier"]
                else:
                    user.phone = data["identifier"]
                user.set_password(data["password"])
                invite = data.get("invite_code")
                if invite:
                    user.is_approved = True
                    user.approved_at = timezone.now()
                    user.cohort = invite.cohort
                    InviteCode.objects.filter(pk=invite.pk).update(uses_left=F("uses_left") - 1)
                user.save()
            login(request, user, backend="accounts.backends.EmailOrPhoneBackend")
            if user.is_approved:
                messages.success(request, _("Welcome to HERworld! Your account is ready."))
            else:
                messages.success(
                    request,
                    _("Welcome to HERworld! You can start learning now. The team will confirm your "
                      "place in the programme within 2–3 working days."),
                )
            lang = user.preferred_language
            # Back to the lesson or quiz the visitor tried to open before joining, if any.
            next_url = request.POST.get("next") or request.GET.get("next")
            if next_url and url_has_allowed_host_and_scheme(next_url, {request.get_host()}):
                return _switch_language(request, redirect(next_url), lang)
            return _switch_language(request, redirect(_localized("learning:path", lang)), lang)
    else:
        form = RegisterForm(initial={"preferred_language": translation.get_language()})
    return render(request, "accounts/register.html", {"form": form, "next": request.GET.get("next", "")})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("learning:path")
    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.user
        login(request, user)
        next_url = request.POST.get("next") or request.GET.get("next")
        if next_url and url_has_allowed_host_and_scheme(next_url, {request.get_host()}):
            return redirect(next_url)
        lang = user.preferred_language
        target = reverse("team:dashboard") if user.is_staff else _localized("learning:path", lang)
        return _switch_language(request, redirect(target), lang)
    return render(request, "accounts/login.html", {"form": form, "next": request.GET.get("next", "")})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, _("You are logged out. See you soon!"))
    return redirect("core:home")


@login_required
def account(request):
    user = request.user
    profile_form = ProfileForm(instance=user, prefix="profile")
    password_form = PasswordChangeForm(user, prefix="pw")
    if request.method == "POST":
        if "save_profile" in request.POST:
            profile_form = ProfileForm(request.POST, instance=user, prefix="profile")
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, _("Your details are saved."))
                lang = user.preferred_language
                return _switch_language(request, redirect(_localized("accounts:account", lang)), lang)
        elif "change_password" in request.POST:
            password_form = PasswordChangeForm(user, request.POST, prefix="pw")
            if password_form.is_valid():
                password_form.save()
                update_session_auth_hash(request, password_form.user)
                messages.success(request, _("Your password is changed."))
                return redirect("accounts:account")
    return render(request, "accounts/account.html", {
        "profile_form": profile_form,
        "password_form": password_form,
    })


@login_required
def download_my_data(request):
    """Everything HERworld holds about the person, as a JSON file."""
    user = request.user
    data = {
        "account": {
            "preferred_name": user.display_name,
            "email": user.email,
            "phone": user.phone,
            "language": user.preferred_language,
            "goal": user.goal,
            "cohort": user.cohort,
            "approved": user.is_approved,
            "joined": user.date_joined.isoformat(),
            "privacy_consent": user.consent_at.isoformat() if user.consent_at else None,
        },
        "activities": [
            {"activity": str(a.activity), "score": a.score, "total": a.total,
             "completed": a.completed_at.isoformat() if a.completed_at else None}
            for a in user.attempts.select_related("activity")
        ],
        "mentor_requests": [
            {"topic": r.get_topic_display(), "message": r.message, "status": r.status,
             "created": r.created_at.isoformat()}
            for r in user.mentor_requests.all()
        ],
        "survey_answers": [
            {"survey": str(r.survey), "date": r.created_at.isoformat(),
             "answers": {str(a.question): a.value for a in r.answers.select_related("question")}}
            for r in user.survey_responses.select_related("survey")
        ],
        "certificates": [
            {"code": c.code, "issued": c.issued_on.isoformat()} for c in user.certificates.all()
        ],
    }
    response = HttpResponse(json.dumps(data, ensure_ascii=False, indent=2), content_type="application/json")
    response["Content-Disposition"] = 'attachment; filename="my-herworld-data.json"'
    return response


@login_required
def delete_account(request):
    form = DeleteAccountForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = request.user
        logout(request)
        user.delete()
        messages.success(request, _("Your account and all your information have been deleted."))
        return redirect("core:home")
    return render(request, "accounts/delete.html", {"form": form})
