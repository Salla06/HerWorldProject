from django.urls import path

from . import views

app_name = "learning"

urlpatterns = [
    path("my-path/", views.path, name="path"),
    path("learn/", views.track_list, name="tracks"),
    path("quizzes/", views.quiz_list, name="quizzes"),
    path("learn/<slug:slug>/", views.track_detail, name="track"),
    path("activity/<slug:slug>/", views.activity_detail, name="activity"),
    path("activity/<slug:slug>/done/", views.mark_done, name="mark_done"),
    path("minecraft-session/<int:pk>/register/", views.register_session, name="register_session"),
]
