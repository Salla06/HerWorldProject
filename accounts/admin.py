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
