from django.urls import path

from . import views

app_name = "team"

# Team-only pages (not translated, not indexed)
urlpatterns = [
    path("dashboard/", views.team_dashboard, name="dashboard"),
    path("export.csv", views.export_csv, name="export_csv"),
]
