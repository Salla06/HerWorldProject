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
from learning.progress import certificate_progress, completion_date, is_certificate_ready

from .models import Certificate


class ClaimForm(forms.Form):
    name = forms.CharField(
        label=gettext_lazy("Your full name, as it should appear on the certificate"), max_length=120,
        help_text=gettext_lazy("Your full name is printed on the PDF. The public check page shows only your first name."),
    )


@login_required
def my_certificate(request):
    cert = request.user.certificates.filter(is_revoked=False).first()
    done, needed = certificate_progress(request.user)
    form = ClaimForm(request.POST or None, initial={"name": request.user.display_name})
    if request.method == "POST" and not cert and is_certificate_ready(request.user) and form.is_valid():
        cert = Certificate.objects.create(user=request.user, name_on_certificate=form.cleaned_data["name"],
                                          issued_on=completion_date(request.user))
        messages.success(request, _("Congratulations! Your certificate is ready."))
        return redirect("certificates:mine")
    return render(request, "certificates/mine.html", {
        "cert": cert, "done": done, "needed": needed,
        "ready": is_certificate_ready(request.user), "form": form,
    })


def _qr_data_uri(url):
    img = qrcode.make(url, box_size=6, border=1)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


@login_required
def certificate_pdf(request, code):
    cert = get_object_or_404(Certificate, code=code, is_revoked=False)
    if cert.user_id != request.user.id and not request.user.is_team:
        return redirect("certificates:mine")
    from weasyprint import HTML  # imported here: heavy library, only needed for PDFs

    verify_url = settings.SITE_URL + cert.get_verify_url()
    html = render_to_string("certificates/pdf.html", {
        "cert": cert,
        "verify_url": verify_url,
        "qr": _qr_data_uri(verify_url),
        "fonts_dir": (settings.BASE_DIR / "static" / "fonts").as_uri(),
        # The team's logo (transparent PNG), read from disk like the fonts.
        "logo": (settings.BASE_DIR / "static" / "img" / "herworld-logo-640.png").as_uri(),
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
        "tracks": Track.objects.filter(is_published=True, required_for_certificate=True),
    })
