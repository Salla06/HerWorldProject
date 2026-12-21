from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("team/", views.team, name="team"),
    path("community/", views.community, name="community"),
    path("connect/", views.connect, name="connect"),
    path("vacancies/", views.vacancies, name="vacancies"),
    path("privacy/", views.privacy, name="privacy"),
    path("feedback/", views.feedback, name="feedback"),
]
