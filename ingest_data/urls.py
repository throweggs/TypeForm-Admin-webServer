from django.urls import path

from . import views

urlpatterns = [
    path("", views.ingest_page, name="ingest_page"),
    path("bob/", views.ingest_page, name="ingest_page"),
]
