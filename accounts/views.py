import json
import logging

from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth import views as auth_views
from django.contrib.auth.forms import PasswordChangeForm
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import F
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .forms import DeleteAccountForm, LoginForm, ProfileForm, RegisterForm, VerifyCodeForm
from .models import EmailVerification, InviteCode, User

logger = logging.getLogger(__name__)

# Session key holding the id of the person who proved her email + password but has not entered
# her code yet. It is the only way to reach the code page, see EmailVerification.
PENDING_USER_KEY = "pending_verification_user"
# Where to send her once the code is entered (the members-only page she first tried to open).
PENDING_NEXT_KEY = "pending_verification_next"


def _safe_next(request):
    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url and url_has_allowed_host_and_scheme(next_url, {request.get_host()}):
        return next_url
    return None


def _switch_language(request, response, lang):
    translation.activate(lang)
    response.set_cookie("django_language", lang, max_age=60 * 60 * 24 * 365, samesite="Lax")
    return response


def _localized(url_name, lang, **kwargs):
    with translation.override(lang):
        return reverse(url_name, kwargs=kwargs or None)


def _send_code(user):
    """Email a new 6-digit code to `user`. Returns False if the email could not be sent."""
    code = EmailVerification.issue(user)
    with translation.override(user.preferred_language):
        context = {"user": user, "code": code,
                   "hours": int(EmailVerification.CODE_LIFETIME.total_seconds() // 3600)}
        subject = render_to_string("accounts/verification_subject.txt", context).strip()
        body = render_to_string("accounts/verification_email.txt", context)
    try:
        send_mail(subject, body, None, [user.email])
    except Exception:  # SMTP down or misconfigured: let her retry with "send a new code"
        # Never log the address or the code.
        logger.exception("Could not send the email confirmation code to user %s", user.pk)
        return False
    return True


def _start_verification(request, user, force_new=False):
    """Remember who is confirming her email and make sure she has a usable code."""
    request.session[PENDING_USER_KEY] = user.pk
    next_url = _safe_next(request)
    if next_url:
        request.session[PENDING_NEXT_KEY] = next_url
    else:
        request.session.pop(PENDING_NEXT_KEY, None)
    current = EmailVerification.objects.filter(user=user).first()
    needs_code = (force_new or current is None or current.is_expired or current.is_used_up
                  or current.can_resend)
    if needs_code and not _send_code(user):
        messages.error(request, _("We could not send the email just now. Please try "
                                  "\"Send me a new code\" in a minute."))
    return redirect("accounts:verify")


def _pending_user(request):
    pk = request.session.get(PENDING_USER_KEY)
    user = User.objects.filter(pk=pk, is_active=True).first() if pk else None
    if user is None or user.is_email_verified:
        request.session.pop(PENDING_USER_KEY, None)
        return None
    return user


def register(request):
    if request.user.is_authenticated:
        return redirect("learning:path")
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            with transaction.atomic():
                user = User(
                    email=data["email"],
                    display_name=data["display_name"],
                    preferred_language=data["preferred_language"],
                    goals=data["goals"],
                    consent_at=timezone.now(),
                )
                user.set_password(data["password"])
                invite = data.get("invite_code")
                if invite:  # since email-only sign-up, an invite code only places her in a cohort
                    user.cohort = invite.cohort
                    InviteCode.objects.filter(pk=invite.pk).update(uses_left=F("uses_left") - 1)
                user.save()
            lang = user.preferred_language
            response = _start_verification(request, user, force_new=True)
            response["Location"] = _localized("accounts:verify", lang)
            return _switch_language(request, response, lang)
    else:
        form = RegisterForm(initial={"preferred_language": translation.get_language()})
    return render(request, "accounts/register.html", {"form": form, "next": request.GET.get("next", "")})


def verify_email(request):
    """Ask for the 6-digit code; a right code confirms the email and logs her in."""
    if request.user.is_authenticated:
        return redirect("learning:path")
    user = _pending_user(request)
    if user is None:
        messages.info(request, _("Log in with your email and password to confirm your account."))
        return redirect("accounts:login")
    form = VerifyCodeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        verification = EmailVerification.objects.filter(user=user).first()
        if verification is None or verification.is_expired or verification.is_used_up:
            form.add_error("code", _("This code no longer works. Ask for a new code below."))
        elif not verification.matches(form.cleaned_data["code"]):
            if verification.is_used_up:
                form.add_error("code", _("This code is not right, and it is now blocked after "
                                         "too many tries. Ask for a new code below."))
            else:
                form.add_error("code", _("This code is not right. Please check the email and try again."))
        else:
            with transaction.atomic():
                user.mark_email_verified()
                verification.delete()
            request.session.pop(PENDING_USER_KEY, None)
            next_url = request.session.pop(PENDING_NEXT_KEY, None)
            login(request, user, backend="accounts.backends.EmailOrPhoneBackend")
            messages.success(request, _("Your email is confirmed. Your application is now with the HERworld team."))
            lang = user.preferred_language
            # Back to the lesson or quiz she tried to open before joining, if any (checked when stored).
            target = next_url or _localized("learning:path", lang)
            return _switch_language(request, redirect(target), lang)
    return render(request, "accounts/verify.html", {"form": form, "email": user.email})


@require_POST
def resend_code(request):
    user = _pending_user(request)
    if user is None:
        return redirect("accounts:login")
    current = EmailVerification.objects.filter(user=user).first()
    if current is not None and not current.can_resend:
        messages.info(request, _("We just sent you a code. Please wait a minute before asking for another one."))
    elif _send_code(user):
        messages.success(request, _("We sent you a new code. Check your inbox and your spam folder."))
    else:
        messages.error(request, _("We could not send the email just now. Please try again in a minute."))
    return redirect("accounts:verify")


def login_view(request):
    if request.user.is_authenticated:
        return redirect("learning:path")
    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.user
        if not user.is_email_verified:
            # Right password, email not confirmed yet: no session, go to the code page instead.
            return _start_verification(request, user)
        login(request, user)
        next_url = _safe_next(request)
        if next_url:
            return redirect(next_url)
        lang = user.preferred_language
        target = reverse("team:dashboard") if user.is_staff else _localized("learning:path", lang)
        return _switch_language(request, redirect(target), lang)
    return render(request, "accounts/login.html", {"form": form, "next": request.GET.get("next", "")})


class PasswordResetConfirmView(auth_views.PasswordResetConfirmView):
    """Setting a new password from the emailed link also proves she owns the address.

    This matters if someone else signed up with her email and never confirmed it: she cannot
    create a new account (the email is taken), but she can reset the password and get in.
    """

    def form_valid(self, form):
        response = super().form_valid(form)
        form.user.mark_email_verified()
        EmailVerification.objects.filter(user=form.user).delete()
        return response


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
            "email_confirmed": user.email_verified_at.isoformat() if user.email_verified_at else None,
            "language": user.preferred_language,
            "goals": user.goal_list,
            "cohort": user.cohort,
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
