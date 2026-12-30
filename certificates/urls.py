from django.urls import path

from . import views

app_name = "certificates"

urlpatterns = [
    path("", views.my_certificate, name="mine"),
    path("academy/", views.academy_certificate, name="academy"),
    path("pdf/<str:code>/", views.certificate_pdf, name="pdf"),
    path("check/", views.verify, name="verify_form"),
    path("check/<str:code>/", views.verify, name="verify"),
]
