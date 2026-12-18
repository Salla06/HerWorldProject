from django.urls import path

from . import views

app_name = "surveys"

urlpatterns = [
    path("<slug:slug>/", views.take_survey, name="take"),
]
