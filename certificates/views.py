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
from learning.progress import (area_progress, certificate_progress, completion_date, is_certificate_ready,
                               is_consultation_open)

from .models import Certificate


class ClaimForm(forms.Form):
    """The certificate has an English and an Armenian half, so it can carry the name twice."""

    name = forms.CharField(
        label=gettext_lazy("Your full name in Latin letters"), max_length=120,
        help_text=gettext_lazy("Your full name is printed on the PDF. The public check page shows only your first name."),
    )
    name_in_armenian = forms.CharField(
        label=gettext_lazy("Your full name in Armenian letters"), max_length=120, required=False,
        help_text=gettext_lazy("Optional. If you leave it empty, both halves show the name above."),
    )


@login_required
def my_certificate(request):
    mine = request.user.certificates.filter(is_revoked=False).order_by("-issued_on", "-id")
    cert = mine.filter(kind=Certificate.Kind.AREAS).first()
    areas = area_progress(request.user)
    ready = is_certificate_ready(request.user, areas)
    form = ClaimForm(request.POST or None, initial={"name": request.user.display_name})
    if request.method == "POST" and not cert and ready and form.is_valid():
        cert = Certificate.objects.create(
            user=request.user, name_on_certificate=form.cleaned_data["name"],
            name_in_armenian=form.cleaned_data["name_in_armenian"], issued_on=completion_date(areas))
        messages.success(request, _("Congratulations! Your certificate is ready."))
        return redirect("certificates:mine")
    done, needed = certificate_progress(request.user, areas)
    return render(request, "certificates/mine.html", {
        "cert": cert, "older": mine.exclude(kind=Certificate.Kind.AREAS), "areas": areas, "done": done,
        "needed": needed, "ready": ready, "form": form, "consultation_open": is_consultation_open(request.user, areas),
    })


def _qr_data_uri(url):
    img = qrcode.make(url, box_size=6, border=1)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _name_size(cert):
    """Letter size (pt) of the name on the certificate in two languages, where it has half the width and room for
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
    # The first certificates keep the design and the text they were given with.
    old_path = cert.kind == Certificate.Kind.PATHWAY
    html = render_to_string("certificates/pdf.html" if old_path else "certificates/pdf_bilingual.html", {
        "cert": cert,
        "verify_url": verify_url,
        "qr": _qr_data_uri(verify_url),
        "name_size": _name_size(cert),
        "fonts_dir": (settings.BASE_DIR / "static" / "fonts").as_uri(),
        # The team's logo (transparent PNG), read from disk like the fonts.
        "logo": (settings.BASE_DIR / "static" / "img" / "herworld-logo-640.png").as_uri(),
        # "HERworld" without the globe, for the top of the certificate in two languages.
        "wordmark": (settings.BASE_DIR / "static" / "img" / "herworld-wordmark.png").as_uri(),
    }, request=request)
    pdf = HTML(string=html, base_url=str(settings.BASE_DIR)).write_pdf()
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="HERworld-certificate-{cert.code}.pdf"'
    return response


def verify(request, code=None):
    code = (code or request.GET.get("code") or "").strip().upper()
    cert = Certificate.objects.filter(code=code).first() if code else None
    includes = []
    if cert and cert.kind == Certificate.Kind.AREAS:
        includes = Track.Category.labels
    elif cert:
        old = ({"counts_for_academy": True} if cert.kind == Certificate.Kind.ACADEMY else {"required_for_certificate": True})
        includes = Track.objects.filter(is_published=True, **old)
    return render(request, "certificates/verify.html", {
        "code": code, "cert": cert, "includes": includes,
        "academy": bool(cert and cert.kind == Certificate.Kind.ACADEMY),
    })
