from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"
    verbose_name = "HERworld"

    def ready(self):
        # The admin's language tabs need jQuery UI. django-modeltranslation loads it from Google's
        # servers; we serve our own copy instead (works offline, no third-party requests).
        from modeltranslation import admin as mt_admin

        for cls in (mt_admin.TabbedTranslationAdmin, mt_admin.TabbedDjangoJqueryTranslationAdmin,
                    mt_admin.TabbedExternalJqueryTranslationAdmin):
            media = getattr(cls, "Media", None)
            if media is not None and hasattr(media, "js"):
                media.js = tuple("vendor/jquery-ui.min.js" if "jqueryui" in js or "jquery-ui" in js else js
                                 for js in media.js)
