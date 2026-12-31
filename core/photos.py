"""Portraits uploaded in the admin, made ready for the public site."""
from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

SIDE = 800  # pixels: sharp at the largest size shown (224 px) on phones with a 3x screen


def web_portrait(upload):
    """Return a square JPEG of at most 800 px.

    A phone photo weighs several megabytes, too much for visitors on mobile data. It also often holds
    the place where it was taken: the new file is written without any of that hidden data.
    """
    upload.seek(0)
    image = ImageOps.exif_transpose(Image.open(upload)).convert("RGB")
    side = min(*image.size, SIDE)
    # Faces are usually above the middle of a tall photo, so keep more of the top.
    image = ImageOps.fit(image, (side, side), Image.Resampling.LANCZOS, centering=(0.5, 0.3))
    out = BytesIO()
    image.save(out, "JPEG", quality=85, optimize=True, progressive=True)
    return ContentFile(out.getvalue(), name=f"{Path(upload.name).stem}.jpg")
