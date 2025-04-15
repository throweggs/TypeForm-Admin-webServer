from django.urls import path

from . import views

urlpatterns = [
    path("", views.ingest_page, name="ingest_page"),
]
