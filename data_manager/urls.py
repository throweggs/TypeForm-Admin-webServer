from django.urls import path

from . import views

urlpatterns = [
    path("", views.home_page, name="home_page"),
    path(
        "<str:typeform_id>/",
        views.data_manager_pages,
        name="data_manager_pages",
    ),
    path(
        "<str:typeform_id>/<int:page>/",
        views.data_manager_pages,
        name="data_manager_pages",
    ),
    path("typeform_key/", views.typeform_key, name="typeform_key"),
    path("capitan_credentials/", views.capitan_credentials, name="capitan_credentials"),
    path("ping/", views.ping, name="ping"),
    path(
        "<str:typeform_id>/pdf/",
        views.generate_pdf,
        name="generate_pdf",
    ),
    path(
        r"<str:typeform_id>/pdf/<str:answers>/",
        views.generate_pdf,
        name="generate_pdf",
    ),
]
