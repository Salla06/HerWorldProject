from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from surveys.models import Survey, SurveyResponse
from surveys.registration import registration_survey

from .forms import GoalsField
from .models import EmailVerification, InviteCode, PilotApplication, User
from .notifications import send_application_result


class GoalFilter(admin.SimpleListFilter):
    """Filter by one goal; someone with several goals appears under each of them."""

    title = _("goal")
    parameter_name = "goal"

    def lookups(self, request, model_admin):
        return User.Goal.choices

    def queryset(self, request, queryset):
        if self.value() in User.Goal.values:
            return queryset.filter(goals__contains=self.value())
        return queryset


class ParticipantChangeForm(UserChangeForm):
    goals = GoalsField(required=False, help_text="")


class GoalsDisplayMixin:
    @admin.display(description=_("goals"))
    def goals_display(self, obj):
        return obj.get_goals_display()


class EmailConfirmedFilter(admin.SimpleListFilter):
    title = _("email confirmed")
    parameter_name = "email_confirmed"

    def lookups(self, request, model_admin):
        return (("yes", _("Yes")), ("no", _("No")))

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.filter(email_verified_at__isnull=False)
        if self.value() == "no":
            return queryset.filter(email_verified_at__isnull=True)
        return queryset


@admin.register(User)
class UserAdmin(GoalsDisplayMixin, BaseUserAdmin, ModelAdmin):
    form = ParticipantChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm

    list_display = ("display_name", "contact_display", "role", "email_confirmed", "application_status",
                    "cohort", "goals_display", "preferred_language", "date_joined")
    list_filter = (EmailConfirmedFilter, "application_status", "role", "cohort", GoalFilter, "preferred_language")
    search_fields = ("display_name", "email", "phone", "cohort")
    ordering = ("-date_joined",)
    actions = ["mark_email_confirmed"]
    # The application status changes only through the actions in Pilot applications, which also
    # email her the result; editing the field here would change it silently.
    readonly_fields = ("public_id", "date_joined", "last_login", "consent_at", "email_verified_at",
                       "application_status", "application_decided_at", "application_decided_by")

    fieldsets = (
        (_("Person"), {"fields": ("display_name", "email", "phone", "preferred_language", "goals")}),
        (_("Programme"), {"fields": ("role", "email_verified_at", "application_status", "application_decided_at",
                                     "application_decided_by", "cohort", "consent_at")}),
        (_("Password"), {
            "fields": ("password",),
            "description": _("Participants can reset a forgotten password themselves from the login "
                             "page. If that fails, use the 'Reset password' link here to set a "
                             "temporary one and tell her in person."),
        }),
        (_("Access to this admin"), {
            "classes": ["collapse"],
            "fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions"),
        }),
        (_("System"), {"classes": ["collapse"], "fields": ("username", "public_id", "date_joined", "last_login")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("display_name", "email", "phone", "role",
                                                  "password1", "password2")}),
    )

    # --- Privilege boundaries ---------------------------------------------------
    # Facilitators need "change user" to help participants (confirm an email by hand, reset a password).
    # In Django's stock UserAdmin that permission also lets them edit is_superuser, groups and
    # permissions (including on their own account), which is equivalent to full admin access.
    # Only superusers may change access rights, team roles, or anything about team accounts.
    ACCESS_FIELDS = ("is_staff", "is_superuser", "groups", "user_permissions")
    # Roles a non-superuser may give: "mentor" is needed for mentor matching. Facilitator/admin
    # roles grant team access (draft guides, any certificate), so only superusers assign them.
    ROLES_FOR_FACILITATORS = (User.Role.LEARNER, User.Role.MENTOR)

    def _is_protected(self, request, obj):
        """True if `obj` is a team account that `request.user` must not edit."""
        if request.user.is_superuser or obj is None:
            return False
        return obj.is_superuser or obj.is_staff or obj.role not in self.ROLES_FOR_FACILITATORS

    def has_change_permission(self, request, obj=None):
        # Also guards the admin "change password" view, which calls this with the target user.
        if obj is not None and obj.pk != request.user.pk and self._is_protected(request, obj):
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj is not None and self._is_protected(request, obj):
            return False
        return super().has_delete_permission(request, obj)

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if not request.user.is_superuser:
            fields += list(self.ACCESS_FIELDS)
            if obj is not None and obj.role not in self.ROLES_FOR_FACILITATORS:
                fields.append("role")  # e.g. a facilitator viewing their own account
        return fields

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == "role" and not request.user.is_superuser:
            kwargs["choices"] = [(v, label) for v, label in User.Role.choices
                                 if v in self.ROLES_FOR_FACILITATORS]
        return super().formfield_for_choice_field(db_field, request, **kwargs)

    def get_actions(self, request):
        actions = super().get_actions(request)
        if not request.user.is_superuser:
            actions.pop("delete_selected", None)  # bulk delete would bypass has_delete_permission(obj)
        return actions

    @admin.display(description=_("Email / phone"))
    def contact_display(self, obj):
        return obj.contact

    @admin.display(description=_("Email confirmed"), boolean=True)
    def email_confirmed(self, obj):
        return obj.is_email_verified

    @admin.action(description=_("Mark email as confirmed"))
    def mark_email_confirmed(self, request, queryset):
        # For support only, e.g. a participant whose code never arrives and whose address the
        # team has checked with her in person.
        n = queryset.filter(email_verified_at__isnull=True).update(email_verified_at=timezone.now())
        EmailVerification.objects.filter(user__in=queryset).delete()
        self.message_user(request, _("%(n)d email address(es) marked as confirmed.") % {"n": n},
                          messages.SUCCESS)

    def save_model(self, request, obj, form, change):
        # An account the team creates by hand has an address the team entered itself, so it
        # does not need a code. Without this, the person could not log in.
        if not change and obj.email and not obj.email_verified_at:
            obj.email_verified_at = timezone.now()
        super().save_model(request, obj, form, change)


@admin.register(InviteCode)
class InviteCodeAdmin(ModelAdmin):
    list_display = ("code", "cohort", "uses_left", "expires_on", "note", "created_at")
    search_fields = ("code", "cohort")


class DecisionFilter(admin.SimpleListFilter):
    """Opens on the applications still waiting, which is what the team needs most days."""
    title = _("decision")
    parameter_name = "decision"

    def lookups(self, request, model_admin):
        return [(v, label) for v, label in User.Application.choices] + [("all", _("All"))]

    def choices(self, changelist):
        value = self.value() or User.Application.PENDING
        for lookup, title in self.lookup_choices:
            yield {
                "selected": value == lookup,
                "query_string": changelist.get_query_string({self.parameter_name: lookup}),
                "display": title,
            }

    def queryset(self, request, queryset):
        value = self.value() or User.Application.PENDING
        return queryset if value == "all" else queryset.filter(application_status=value)


@admin.register(PilotApplication)
class PilotApplicationAdmin(GoalsDisplayMixin, ModelAdmin):
    """The team's list of people who applied to join the pilot, with the two decisions.

    Only learners who confirmed their email are listed: an unconfirmed address may not be hers,
    and the result email would go to a stranger. A waiting application appears once she has answered
    the registration questionnaire, which is the last step of signing up. Nothing here can be edited by hand; the actions
    record who decided and when, and email her the result in her language.
    """

    list_display = ("display_name", "email", "goals_display", "preferred_language", "date_joined",
                    "application_status", "application_decided_at")
    list_filter = (DecisionFilter, GoalFilter, "preferred_language")
    search_fields = ("display_name", "email")
    ordering = ("date_joined",)  # first come, first seen
    actions = ["accept", "waitlist"]
    fields = ("display_name", "email", "goals_display", "preferred_language", "date_joined",
              "application_status", "application_decided_at", "application_decided_by")
    readonly_fields = fields

    def get_queryset(self, request):
        applications = (super().get_queryset(request)
                        .filter(role=User.Role.LEARNER, is_staff=False, email_verified_at__isnull=False)
                        .select_related("application_decided_by"))
        if registration_survey() is not None:
            answered = SurveyResponse.objects.filter(survey__kind=Survey.Kind.BASELINE).values("user")
            applications = applications.exclude(~Q(pk__in=answered), application_status=User.Application.PENDING)
        return applications

    def has_add_permission(self, request):
        return False  # people apply through the sign-up page

    def has_delete_permission(self, request, obj=None):
        return False  # deleting an account is done from Participants, by a superuser

    def _decide(self, request, queryset, status, done_message):
        sent = failed = 0
        now = timezone.now()
        for user in queryset:
            user.application_status = status
            user.application_decided_at = now
            user.application_decided_by = request.user
            user.save(update_fields=["application_status", "application_decided_at", "application_decided_by"])
            if send_application_result(user):
                sent += 1
            else:
                failed += 1
        self.message_user(request, done_message % {"n": sent + failed}, messages.SUCCESS)
        if failed:
            self.message_user(
                request,
                _("%(n)d email(s) could not be sent. Check the email settings, then run the same "
                  "action again on these people to resend.") % {"n": failed},
                messages.WARNING,
            )

    @admin.action(description=_("Accept into the pilot and email her"), permissions=["change"])
    def accept(self, request, queryset):
        self._decide(request, queryset, User.Application.ACCEPTED,
                     _("%(n)d application(s) accepted."))

    @admin.action(description=_("Put on the waiting list and email her"), permissions=["change"])
    def waitlist(self, request, queryset):
        self._decide(request, queryset, User.Application.WAITLISTED,
                     _("%(n)d application(s) put on the waiting list."))
