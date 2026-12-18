from django.urls import path

from . import views

app_name = "mentoring"

urlpatterns = [
    path("", views.request_mentor, name="request"),
]
