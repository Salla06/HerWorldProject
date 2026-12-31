import base64
import io

import qrcode
from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from learning.models import Track
from learning.progress import (academy_completion_date, academy_progress, certificate_progress, completion_date,
                               is_academy_ready, is_certificate_ready, programme_activities)
from learning.tree import progress_blossom

from .models import Certificate


class ClaimForm(forms.Form):
    name = forms.CharField(
        label=gettext_lazy("Your full name, as it should appear on the certificate"), max_length=120,
        help_text=gettext_lazy("Your full name is printed on the PDF. The public check page shows only your first name."),
    )


class AcademyClaimForm(ClaimForm):
    """The Academy certificate has an English and an Armenian half, so it can carry the name twice."""

    name = forms.CharField(
        label=gettext_lazy("Your full name in Latin letters"), max_length=120,
        help_text=gettext_lazy("Your full name is printed on the PDF. The public check page shows only your first name."),
    )
    name_in_armenian = forms.CharField(
        label=gettext_lazy("Your full name in Armenian letters"), max_length=120, required=False,
        help_text=gettext_lazy("Optional. If you leave it empty, both halves show the name above."),
    )


NEW_KEY = "new_certificate"  # session: the kind just created, so the page celebrates it once


def _render_mine(request, form=None, academy_form=None):
    user = request.user
    done, needed = certificate_progress(user)
    return render(request, "certificates/mine.html", {
        "cert": user.certificates.filter(is_revoked=False, kind=Certificate.Kind.PATHWAY).first(),
        "done": done, "needed": needed, "ready": is_certificate_ready(user),
        "programme": programme_activities(user),
        "form": form or ClaimForm(initial={"name": user.display_name}),
        "academy": _academy(user, academy_form),
        "new": request.session.pop(NEW_KEY, ""),
    })


@login_required
def my_certificate(request):
    has_one = request.user.certificates.filter(is_revoked=False, kind=Certificate.Kind.PATHWAY).exists()
    form = ClaimForm(request.POST or None, initial={"name": request.user.display_name})
    if request.method == "POST" and not has_one and is_certificate_ready(request.user) and form.is_valid():
        Certificate.objects.create(user=request.user, name_on_certificate=form.cleaned_data["name"],
                                   issued_on=completion_date(request.user))
        request.session[NEW_KEY] = Certificate.Kind.PATHWAY.value
        messages.success(request, _("Congratulations! Your certificate is ready."))
        return redirect("certificates:mine")
    return _render_mine(request, form=form)


def _academy(user, form=None):
    """What the Academy half of the page shows, or None while no topic counts for that certificate."""
    done, needed = academy_progress(user)
    if not needed:
        return None
    return {
        "cert": user.certificates.filter(is_revoked=False, kind=Certificate.Kind.ACADEMY).first(),
        "done": done, "needed": needed, "ready": is_academy_ready(user),
        "blossom": progress_blossom(done, needed),
        "tracks": Track.objects.filter(is_published=True, counts_for_academy=True),
        "form": form or AcademyClaimForm(prefix="academy", initial={"name": user.display_name}),
    }


@login_required
def academy_certificate(request):
    """Create the Academy certificate. The page itself is `my_certificate`; this only takes its form."""
    form = AcademyClaimForm(request.POST or None, prefix="academy")
    academy = _academy(request.user, form)
    if request.method != "POST" or not academy or academy["cert"] or not academy["ready"]:
        return redirect("certificates:mine")
    if not form.is_valid():
        return _render_mine(request, academy_form=form)
    Certificate.objects.create(
        user=request.user, kind=Certificate.Kind.ACADEMY, name_on_certificate=form.cleaned_data["name"],
        name_in_armenian=form.cleaned_data["name_in_armenian"], issued_on=academy_completion_date(request.user))
    request.session[NEW_KEY] = Certificate.Kind.ACADEMY.value
    messages.success(request, _("Congratulations! Your certificate is ready."))
    return redirect("certificates:mine")


def _qr_data_uri(url):
    img = qrcode.make(url, box_size=6, border=1)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _academy_name_size(cert):
    """Letter size (pt) of the name on the Academy certificate, where it has half the width and room for
    two lines at most, three in the smallest size. Both halves use the same size."""
    longest = max(len(cert.name_on_certificate), len(cert.name_in_armenian))
    return 19 if longest <= 28 else 14 if longest <= 60 else 10


@login_required
def certificate_pdf(request, code):
    cert = get_object_or_404(Certificate, code=code, is_revoked=False)
    if cert.user_id != request.user.id and not request.user.is_team:
        return redirect("certificates:mine")
    from weasyprint import HTML  # imported here: heavy library, only needed for PDFs

    verify_url = settings.SITE_URL + cert.get_verify_url()
    academy = cert.kind == Certificate.Kind.ACADEMY
    html = render_to_string("certificates/pdf_academy.html" if academy else "certificates/pdf.html", {
        "cert": cert,
        "verify_url": verify_url,
        "qr": _qr_data_uri(verify_url),
        "name_size": _academy_name_size(cert),
        "fonts_dir": (settings.BASE_DIR / "static" / "fonts").as_uri(),
        # The team's logo (transparent PNG), read from disk like the fonts.
        "logo": (settings.BASE_DIR / "static" / "img" / "herworld-logo-640.png").as_uri(),
        # "HERworld" without the globe, for the top of the Academy certificate.
        "wordmark": (settings.BASE_DIR / "static" / "img" / "herworld-wordmark.png").as_uri(),
    }, request=request)
    pdf = HTML(string=html, base_url=str(settings.BASE_DIR)).write_pdf()
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="HERworld-certificate-{cert.code}.pdf"'
    return response


def verify(request, code=None):
    code = (code or request.GET.get("code") or "").strip().upper()
    cert = Certificate.objects.filter(code=code).first() if code else None
    return render(request, "certificates/verify.html", {
        "code": code, "cert": cert,
        "academy": bool(cert and cert.kind == Certificate.Kind.ACADEMY),
        "tracks": Track.objects.filter(is_published=True, **(
            {"counts_for_academy": True} if cert and cert.kind == Certificate.Kind.ACADEMY
            else {"required_for_certificate": True})),
    })
