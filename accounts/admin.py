from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from .models import InviteCode, User


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm

    list_display = ("display_name", "contact_display", "role", "is_approved", "cohort", "goal",
                    "preferred_language", "date_joined")
    list_filter = ("is_approved", "role", "cohort", "goal", "preferred_language")
    search_fields = ("display_name", "email", "phone", "cohort")
    ordering = ("-date_joined",)
    actions = ["approve_selected"]
    readonly_fields = ("public_id", "date_joined", "last_login", "consent_at", "approved_at")

    fieldsets = (
        (_("Person"), {"fields": ("display_name", "email", "phone", "preferred_language", "goal")}),
        (_("Programme"), {"fields": ("role", "is_approved", "approved_at", "cohort", "consent_at")}),
        (_("Password"), {
            "fields": ("password",),
            "description": _("For phone-only participants who forgot their password: use the "
                             "'Reset password' link here to set a temporary one and tell them in person."),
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
    # Facilitators need "change user" to approve participants and reset phone-only passwords.
    # In Django's stock UserAdmin that permission also lets them edit is_superuser, groups and
    # permissions — including on their own account — which is equivalent to full admin access.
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

    @admin.action(description=_("Approve selected participants"))
    def approve_selected(self, request, queryset):
        n = queryset.filter(is_approved=False).update(is_approved=True, approved_at=timezone.now())
        self.message_user(request, _("%(n)d participant(s) approved.") % {"n": n}, messages.SUCCESS)

    def save_model(self, request, obj, form, change):
        if obj.is_approved and not obj.approved_at:
            obj.approved_at = timezone.now()
        super().save_model(request, obj, form, change)


@admin.register(InviteCode)
class InviteCodeAdmin(ModelAdmin):
    list_display = ("code", "cohort", "uses_left", "expires_on", "note", "created_at")
    search_fields = ("code", "cohort")
